"""The committed example files and reports are exactly what the scripts write."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODEL = load("make_model_data").render_files() | load("make_texas_data").render_files()
REPORTS = load("build_reports").render_all()
#: Reports built from a public extract in examples/public/ carry its notice instead.
PUBLIC = {name for name in REPORTS if name.startswith("calendar-")}
#: The published schedule behind the calendar extract, as its reports cite it.
HARRIS_2027_SCHEDULE = (
    "https://auditor.harriscountytx.gov/Portals/auditor/documents/"
    "CY%202027%20Court%20Schedule%20AP%20Deadlines%20Settlement%20Schedule.pdf"
)


@pytest.mark.parametrize("name", sorted(MODEL))
def test_model_files_are_reproducible(name: str) -> None:
    assert (ROOT / "examples" / name).read_text(encoding="utf-8") == MODEL[name], (
        f"examples/{name} is stale: run python scripts/make_model_data.py"
    )


@pytest.mark.parametrize("name", sorted(REPORTS))
def test_example_reports_are_current(name: str) -> None:
    assert (ROOT / "examples" / "reports" / name).read_text(encoding="utf-8") == REPORTS[name], (
        f"examples/reports/{name} is stale: run python scripts/build_reports.py"
    )


@pytest.mark.parametrize("name", sorted(set(REPORTS) - PUBLIC))
def test_every_example_report_says_it_comes_from_synthetic_data(name: str) -> None:
    assert "SYNTHETIC MODEL DATA" in REPORTS[name], f"examples/reports/{name} lost the notice"


@pytest.mark.parametrize("name", sorted(PUBLIC))
def test_reports_from_public_extracts_name_their_source(name: str) -> None:
    assert "PUBLIC SOURCE EXTRACT" in REPORTS[name]
    assert "SYNTHETIC" not in REPORTS[name]
    assert f"Source: {HARRIS_2027_SCHEDULE} (read " in REPORTS[name]
