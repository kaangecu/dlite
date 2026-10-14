#!/usr/bin/env bash
# Record ENTSO-E Transparency Platform responses for one delivery day as test fixtures (#16).
#
# Usage: scripts/record_entsoe_fixtures.sh [YYYY-MM-DD] [OUT_DIR]
#   defaults: 2025-10-08 (same day as the SMARD fixtures), packages/dl_data/tests/fixtures/entsoe
#
# Downloads four XML documents for the Europe/Berlin delivery day (period computed in UTC,
# so DST days get 23 or 25 hours):
#   A44            day-ahead prices, DE-LU (contract_MarketAgreement.type=A01)
#   A65 + A16      actual total load, DE-LU
#   A75 + A16      actual generation per production type, DE-LU
#   A11            physical flows France -> DE-LU
# EIC area codes: DE-LU = 10Y1001A1001A82H, France = 10YFR-RTE------C.
# API guide: https://transparency.entsoe.eu/content/static_content/Static%20content/web%20api/Guide.html
#
# The token comes from ENTSOE_API_TOKEN, or else from the repo's .env (read in a subshell). It is
# never printed and never on a command line: curl reads it from a config on stdin. The script
# fails if any request fails and checks that the token did not end up in a saved file.
set -euo pipefail

repo=$(cd "$(dirname "$0")/.." && pwd)
day=${1:-2025-10-08}
out=${2:-$repo/packages/dl_data/tests/fixtures/entsoe}

token=${ENTSOE_API_TOKEN:-}
if [[ -z $token && -f $repo/.env ]]; then
  token=$(set +u; set -a; . "$repo/.env"; printf '%s' "${ENTSOE_API_TOKEN:-}")
fi
if [[ -z $token ]]; then
  echo "ENTSOE_API_TOKEN is not set (environment or $repo/.env)" >&2
  exit 1
fi

read -r start end < <(python3 - "$day" <<'PY'
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

day = datetime.fromisoformat(sys.argv[1]).replace(tzinfo=ZoneInfo("Europe/Berlin"))
fmt = lambda t: t.astimezone(timezone.utc).strftime("%Y%m%d%H%M")
print(fmt(day), fmt(day + timedelta(days=1)))  # wall-clock +1 day = next Berlin midnight
PY
)

DE=10Y1001A1001A82H
FR=10YFR-RTE------C
mkdir -p "$out"

get() {
  local file=$1
  shift
  printf 'data-urlencode = "securityToken=%s"\n' "$token" |
    curl -sS --fail -G https://web-api.tp.entsoe.eu/api -K - \
      --data-urlencode "periodStart=$start" --data-urlencode "periodEnd=$end" \
      "$@" -o "$out/$file"
  echo "saved $out/$file"
}

get "A44_DE-LU_$day.xml" --data-urlencode documentType=A44 \
  --data-urlencode in_Domain=$DE --data-urlencode out_Domain=$DE \
  --data-urlencode contract_MarketAgreement.type=A01
get "A65_DE-LU_$day.xml" --data-urlencode documentType=A65 --data-urlencode processType=A16 \
  --data-urlencode outBiddingZone_Domain=$DE
get "A75_DE-LU_$day.xml" --data-urlencode documentType=A75 --data-urlencode processType=A16 \
  --data-urlencode in_Domain=$DE
get "A11_FR-to-DE-LU_$day.xml" --data-urlencode documentType=A11 \
  --data-urlencode in_Domain=$DE --data-urlencode out_Domain=$FR

if grep -rqF -f <(printf '%s\n' "$token") "$out"; then
  echo "WARNING: the token appears in a saved file; do not commit $out" >&2
  exit 1
fi
echo "ok: period $start-$end UTC, token not in any saved file"
