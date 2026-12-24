"""Extract the sources of the Airbnb NYC pipeline into the local raw folder.

Any problem raises and ends the script with a non-zero exit code, so Airflow
marks the task as failed instead of carrying on with missing data.
"""

import argparse
import io
import logging
import os
import re
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

RATES_URL = "https://api.exchangerate-api.com/v4/latest/USD"
NEIGHBORHOODS_URL = "https://en.wikipedia.org/wiki/List_of_Manhattan_neighborhoods"
# Wikipedia rejects requests that do not identify the client
HEADERS = {"User-Agent": "airbnb-nyc-elt/1.0 (https://github.com/maxifalco18/proyecto_integrador_M3)"}
TIMEOUT_SECONDS = 10

# Columns that sql/01_staging/load_staging.sql loads, in the order of the file
AIRBNB_COLUMNS = [
    "id", "name", "host_id", "host_name", "neighbourhood_group", "neighbourhood",
    "latitude", "longitude", "room_type", "price", "minimum_nights", "number_of_reviews",
    "last_review", "reviews_per_month", "calculated_host_listings_count", "availability_365",
]


def save_to_raw(df: pd.DataFrame, source: str, output_format: str) -> Path:
    """Save one file per source and day. Running again on the same day replaces it."""
    today = date.today().isoformat()
    path = Path(os.getenv("RAW_PATH", "data/raw")) / source / today / f"{source}_{today}.{output_format}"
    path.parent.mkdir(parents=True, exist_ok=True)
    if output_format == "csv":
        df.to_csv(path, index=False, encoding="utf-8")
    elif output_format == "json":
        df.to_json(path, orient="records", lines=True)
    else:
        raise ValueError(f"unsupported format: {output_format}")
    logger.info("saved %d rows to %s", len(df), path)
    return path


def fetch(url: str) -> requests.Response:
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response


def check_airbnb_csv(path: str) -> int:
    """Check the Airbnb file before it is uploaded as is. Returns its number of rows."""
    df = pd.read_csv(path, dtype=str)
    if list(df.columns) != AIRBNB_COLUMNS:
        raise ValueError(f"unexpected columns in {path}: {list(df.columns)}")
    if df.empty:
        raise ValueError(f"{path} has no rows")
    logger.info("%s is valid: %d rows", path, len(df))
    return len(df)


def ingest_exchange_rates() -> Path:
    data = fetch(RATES_URL).json()
    if not data.get("rates"):
        raise ValueError("the exchange rates API returned no rates")
    df = pd.DataFrame(data["rates"].items(), columns=["currency", "rate"])
    df["base"] = data["base"]
    df["date"] = data["date"]
    df["timestamp"] = data.get("time_last_updated")
    return save_to_raw(df, "exchange_rates", "json")


def parse_neighborhoods(html: str) -> pd.DataFrame:
    """Read the name and limits of each neighborhood from the tables of the page."""
    frames = []
    for table in BeautifulSoup(html, "html.parser").find_all("table", {"class": "wikitable"}):
        df = pd.read_html(io.StringIO(str(table)))[0]
        if df.shape[1] == 2 and "name" in str(df.columns[0]).lower():
            df.columns = ["neighborhood", "limits"]
            frames.append(df)
    if not frames:
        raise ValueError("no neighborhood tables found: the page may have changed")
    result = pd.concat(frames, ignore_index=True)
    # Drop footnote marks such as "[a]"
    return result.apply(lambda col: col.map(lambda v: re.sub(r"\[\w+\]", "", str(v)).strip()))


def ingest_neighborhoods() -> Path:
    return save_to_raw(parse_neighborhoods(fetch(NEIGHBORHOODS_URL).text), "neighborhoods_wiki", "csv")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, choices=["airbnb", "rates", "neighborhoods"])
    parser.add_argument("--path", help="Airbnb CSV file (required for --source airbnb)")
    args = parser.parse_args()

    if args.source == "airbnb":
        if not args.path:
            parser.error("--path is required for --source airbnb")
        check_airbnb_csv(args.path)
    elif args.source == "rates":
        ingest_exchange_rates()
    else:
        ingest_neighborhoods()


if __name__ == "__main__":
    main()
