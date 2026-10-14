"""Architecture: dl_studies reaches observations only through dl_data.licence_gate."""

from pathlib import Path

from dl_data.licence_gate import ungated_imports

STUDIES_SRC = Path(__file__).parents[1] / "src"


def test_dl_studies_reads_observations_only_through_the_gate() -> None:
    assert ungated_imports(STUDIES_SRC) == []


def test_the_check_catches_a_direct_curated_import(tmp_path: Path) -> None:
    (tmp_path / "report.py").write_text("from dl_data.curated import read_series\n")
    (tmp_path / "annex.py").write_text("import dl_data.curated as c\n")
    (tmp_path / "ok.py").write_text("from dl_data.licence_gate import customer_read\n")

    assert sorted(ungated_imports(tmp_path)) == [
        "annex.py: dl_data.curated",
        "report.py: dl_data.curated",
    ]
