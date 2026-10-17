"""Slice 4b: a validated scenario produces a reproducible run manifest."""

import importlib.metadata
import subprocess
from pathlib import Path

import pytest
from dl_studies.manifest import DirtyTreeError, Manifest, build_manifest, scenario_hash
from dl_studies.scenario import load_scenario
from pydantic import ValidationError

EXAMPLE = Path(__file__).parents[3] / "scenarios" / "example-de-lu.yaml"
REORDERED = """\
seed: 42
solver:
  time_limit_s: 3600.0
  threads: 4
data_snapshot: smard-2025-10-08
weather_years: [2019, 2020]
resolution: 15min
anchor_years: [2030]
zones: [DE-LU, AT, FR, NL, PL]
name: example-de-lu
"""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 (fixed git commands in a temp repo)
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    (repo / "code.py").write_text("x = 1\n")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "init")
    return repo


def test_key_order_does_not_change_the_hash_but_a_value_does(tmp_path: Path) -> None:
    reordered = tmp_path / "reordered.yaml"
    reordered.write_text(REORDERED)
    changed = tmp_path / "changed.yaml"
    changed.write_text(REORDERED.replace("seed: 42", "seed: 43"))

    example = scenario_hash(load_scenario(EXAMPLE))

    assert scenario_hash(load_scenario(reordered)) == example
    assert scenario_hash(load_scenario(changed)) != example


def test_manifest_records_code_data_solver_and_seed(repo: Path) -> None:
    scenario = load_scenario(EXAMPLE)

    manifest = build_manifest(scenario, repo_dir=repo)

    assert manifest.git_sha == git(repo, "rev-parse", "HEAD")
    assert manifest.git_dirty is False
    assert manifest.data_snapshot == "smard-2025-10-08"
    assert (manifest.solver_name, manifest.solver_version) == (
        "highs",
        importlib.metadata.version("highspy"),
    )
    assert manifest.pypsa_version == importlib.metadata.version("pypsa")
    assert manifest.linopy_version == importlib.metadata.version("linopy")
    assert manifest.seed == 42
    assert manifest.scenario_hash == scenario_hash(scenario)


def test_dirty_tree_raises_unless_allowed(repo: Path) -> None:
    (repo / "code.py").write_text("x = 2\n")
    scenario = load_scenario(EXAMPLE)

    with pytest.raises(DirtyTreeError):
        build_manifest(scenario, repo_dir=repo)

    assert build_manifest(scenario, repo_dir=repo, allow_dirty=True).git_dirty is True


def test_typo_fails_before_any_manifest(tmp_path: Path, repo: Path) -> None:
    typo = tmp_path / "typo.yaml"
    typo.write_text(EXAMPLE.read_text().replace("seed:", "sede:"))
    out = tmp_path / "run"

    with pytest.raises(ValidationError, match="sede"):
        build_manifest(load_scenario(typo), repo_dir=repo).write(out)

    assert not out.exists()


def test_manifest_json_round_trips(tmp_path: Path, repo: Path) -> None:
    manifest = build_manifest(load_scenario(EXAMPLE), repo_dir=repo)

    path = manifest.write(tmp_path / "run")

    assert path.name == "manifest.json"
    assert Manifest.read(path) == manifest
