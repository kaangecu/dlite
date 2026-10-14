---
title: "Slice 7a: regelleistung.net FCR and aFRR results ingest"
type: feature
labels: [data, slice-7, clean-room]
milestone: "M1-4 First study"
depends_on: [7, 8]
---

# 020 Slice 7a: regelleistung.net FCR and aFRR results ingest

## Why
Plan data lane M0-1 (regelleistung.net); the battery LP needs FCR/aFRR capacity prices.

## Scope
- `dl_data.sources.regelleistung`: FCR and aFRR capacity auction results (price per product and 4-hour block) from the public data download.
- Raw lake + provenance + pandera + Dagster asset, following 006-008; licence row from the site's terms (cite).

## Acceptance
- [ ] Test first: fixture file parses; a file with an unknown product code fails validation.
- [ ] Asset materialises one partition with a fake client.
- [ ] Licence row exists and the PR quotes the terms used.

## Out of scope
- aFRR energy prices and activation (later, if the LP needs them).
- Curation into observation unless 022 needs it.
