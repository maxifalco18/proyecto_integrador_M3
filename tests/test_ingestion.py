"""Unit tests for the ingestion script. The network is replaced by canned responses."""

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "src" / "ingestion" / "ingest.py"
sys.path.insert(0, str(SCRIPT.parent))

import ingest  # noqa: E402

RATES = {"base": "USD", "date": "2026-01-22", "time_last_updated": 1, "rates": {"USD": 1, "EUR": 0.9}}
PAGE = """
<table class="wikitable">
  <tr><th>Name of the neighborhood</th><th>Limits south to north and east to west</th></tr>
  <tr><td>Inwood[a]</td><td>Above Dyckman Street</td></tr>
</table>
<table class="wikitable"><tr><th>Other</th></tr><tr><td>1</td></tr></table>
<table class="wikitable">
  <tr><th>Name of the neighborhood</th><th>Limits south to north and east to west</th></tr>
  <tr><td>Harlem</td><td>110th to 155th Streets</td></tr>
</table>
"""


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def json(self):
        return json.loads(self.text)


@pytest.fixture(autouse=True)
def raw_path(tmp_path, monkeypatch):
    monkeypatch.setenv("RAW_PATH", str(tmp_path / "raw"))
    return tmp_path / "raw"


def write_airbnb(path, rows=1, columns=None):
    columns = columns or ingest.AIRBNB_COLUMNS
    pd.DataFrame([["1"] * len(columns)] * rows, columns=columns).to_csv(path, index=False)
    return str(path)


def test_rates_are_saved_one_row_per_currency(monkeypatch):
    monkeypatch.setattr(ingest, "fetch", lambda _: FakeResponse(json.dumps(RATES)))
    rows = [json.loads(line) for line in ingest.ingest_exchange_rates().read_text().splitlines()]
    assert [(r["currency"], r["rate"], r["base"]) for r in rows] == [("USD", 1.0, "USD"), ("EUR", 0.9, "USD")]


def test_running_twice_on_the_same_day_keeps_one_file(monkeypatch, raw_path):
    monkeypatch.setattr(ingest, "fetch", lambda _: FakeResponse(json.dumps(RATES)))
    ingest.ingest_exchange_rates()
    ingest.ingest_exchange_rates()
    assert len(list(raw_path.rglob("*.json"))) == 1


def test_empty_rates_fail(monkeypatch):
    monkeypatch.setattr(ingest, "fetch", lambda _: FakeResponse("{}"))
    with pytest.raises(ValueError, match="no rates"):
        ingest.ingest_exchange_rates()


def test_neighborhoods_are_read_from_every_table():
    df = ingest.parse_neighborhoods(PAGE)
    assert df.to_dict("records") == [
        {"neighborhood": "Inwood", "limits": "Above Dyckman Street"},
        {"neighborhood": "Harlem", "limits": "110th to 155th Streets"},
    ]


def test_page_without_tables_fails():
    with pytest.raises(ValueError, match="may have changed"):
        ingest.parse_neighborhoods("<html></html>")


def test_airbnb_file_is_checked(tmp_path):
    assert ingest.check_airbnb_csv(write_airbnb(tmp_path / "ok.csv", rows=3)) == 3
    with pytest.raises(ValueError, match="unexpected columns"):
        ingest.check_airbnb_csv(write_airbnb(tmp_path / "bad.csv", columns=["id", "price"]))
    with pytest.raises(ValueError, match="no rows"):
        ingest.check_airbnb_csv(write_airbnb(tmp_path / "empty.csv", rows=0))


def test_a_failure_ends_with_a_non_zero_exit_code(tmp_path):
    """Airflow relies on the exit code to mark the task as failed."""
    command = [sys.executable, str(SCRIPT), "--source", "airbnb", "--path", str(tmp_path / "missing.csv")]
    assert subprocess.run(command, capture_output=True).returncode != 0
