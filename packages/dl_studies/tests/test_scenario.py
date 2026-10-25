"""Slice 4a: scenario YAML is validated by pydantic before anything heavy is imported."""

import subprocess
import sys
from pathlib import Path

import pytest
from dl_studies.scenario import Scenario, load_scenario
from pydantic import ValidationError

EXAMPLE = Path(__file__).parents[3] / "scenarios" / "example-de-lu.yaml"


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "scenario.yaml"
    path.write_text(text)
    return path


def with_change(old: str, new: str) -> str:
    text = EXAMPLE.read_text()
    assert old in text
    return text.replace(old, new)


def test_example_scenario_loads() -> None:
    scenario = load_scenario(EXAMPLE)

    assert isinstance(scenario, Scenario)
    assert "DE-LU" in scenario.zones
    assert scenario.seed >= 0


def test_misspelt_key_is_rejected_by_name(tmp_path: Path) -> None:
    path = write(tmp_path, with_change("anchor_years:", "anchor_yaers:"))

    with pytest.raises(ValidationError, match="anchor_yaers"):
        load_scenario(path)


@pytest.mark.parametrize(
    ("old", "new", "field"),
    [
        ("- DE-LU", "- DE", "zones"),
        ("seed: 42", "seed: -1", "seed"),
        ("resolution: 15min", "resolution: 5min", "resolution"),
        ("threads: 4", "threads: four", "threads"),
    ],
)
def test_wrong_values_are_rejected(tmp_path: Path, old: str, new: str, field: str) -> None:
    path = write(tmp_path, with_change(old, new))

    with pytest.raises(ValidationError, match=field):
        load_scenario(path)


def test_validation_imports_no_solver() -> None:
    code = (
        "import sys; from dl_studies.scenario import load_scenario; "
        f"load_scenario({str(EXAMPLE)!r}); "
        "print(sorted(m for m in ('highspy', 'linopy', 'pypsa') if m in sys.modules))"
    )
    out = subprocess.run(  # noqa: S603 (fixed interpreter and code)
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )

    assert out.stdout.strip() == "[]"
