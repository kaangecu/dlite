"""Run manifest: everything needed to re-run a result bit for bit."""

import hashlib
import importlib.metadata
import json
import subprocess
from pathlib import Path

from dl_model.solver import HighsSolver
from pydantic import BaseModel, ConfigDict

from dl_studies.scenario import Scenario

MANIFEST_FILE = "manifest.json"


class DirtyTreeError(RuntimeError):
    """Uncommitted changes: the git sha would not identify the code that ran."""


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    git_sha: str
    git_dirty: bool
    data_snapshot: str
    solver_name: str
    solver_version: str
    pypsa_version: str
    linopy_version: str
    seed: int
    scenario_hash: str

    def write(self, run_dir: Path) -> Path:
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / MANIFEST_FILE
        path.write_text(self.model_dump_json(indent=2) + "\n")
        return path

    @classmethod
    def read(cls, path: Path) -> "Manifest":
        return cls.model_validate_json(path.read_text())


def scenario_hash(scenario: Scenario) -> str:
    """sha256 of canonical JSON: sorted keys, no whitespace, so YAML key order is irrelevant."""
    canonical = json.dumps(scenario.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _git(repo_dir: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 (fixed git commands)
        ["git", "-C", str(repo_dir), *args],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def build_manifest(
    scenario: Scenario, *, repo_dir: Path | None = None, allow_dirty: bool = False
) -> Manifest:
    """`repo_dir` defaults to the repo this code runs from, not the current directory."""
    repo = repo_dir or Path(__file__).resolve().parent
    dirty = _git(repo, "status", "--porcelain") != ""
    if dirty and not allow_dirty:
        raise DirtyTreeError(f"uncommitted changes in {repo}; commit or pass allow_dirty=True")
    solver = HighsSolver()
    return Manifest(
        git_sha=_git(repo, "rev-parse", "HEAD"),
        git_dirty=dirty,
        data_snapshot=scenario.data_snapshot,
        solver_name=solver.name,
        solver_version=solver.version,
        pypsa_version=importlib.metadata.version("pypsa"),
        linopy_version=importlib.metadata.version("linopy"),
        seed=scenario.seed,
        scenario_hash=scenario_hash(scenario),
    )
