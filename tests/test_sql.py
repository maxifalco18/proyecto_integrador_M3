"""Run the project's SQL on DuckDB, translated from the Snowflake dialect with sqlglot."""

from pathlib import Path

import duckdb
import pytest
import sqlglot

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"
# Session and file loading statements only make sense in Snowflake
SKIPPED = {"use", "copy", "command"}
DEFAULTS = {
    "id": "1", "name": "Loft", "host_id": "10", "host_name": "Ana",
    "neighbourhood_group": "Manhattan", "neighbourhood": "Harlem",
    "latitude": "40.8", "longitude": "-73.9", "room_type": "Private room", "price": "100",
    "minimum_nights": "1", "number_of_reviews": "3", "last_review": "2019-05-01",
    "reviews_per_month": "0.5", "calculated_host_listings_count": "1", "availability_365": "200",
}


class Warehouse:
    def __init__(self, conn):
        self.conn = conn
        for schema in ("RAW", "STAGING", "CORE", "GOLD"):
            conn.execute(f"CREATE SCHEMA {schema}")
        self.run("01_staging/load_staging.sql", "RAW")

    def run(self, file, schema):
        self.conn.execute(f"SET schema = '{schema}'")
        for statement in sqlglot.parse((SQL_DIR / file).read_text(encoding="utf-8"), read="snowflake"):
            if statement is not None and statement.key not in SKIPPED:
                self.conn.execute(statement.sql("duckdb"))

    def add(self, **values):
        row = {**DEFAULTS, **values}
        self.conn.execute(
            f"INSERT INTO RAW.airbnb_listings_raw ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",
            list(row.values()),
        )

    def build(self):
        self.run("02_core/transform_core.sql", "CORE")
        self.run("03_gold/business_metrics.sql", "GOLD")

    def query(self, sql):
        return self.conn.execute(sql).fetchall()


@pytest.fixture
def warehouse():
    with duckdb.connect() as conn:
        yield Warehouse(conn)


def test_staging_casts_types_and_drops_rows_without_id(warehouse):
    warehouse.add(price="150", host_name=None)
    warehouse.add(id="not-a-number")
    rows = warehouse.query("SELECT listing_id, price, host_name FROM STAGING.stg_listings")
    assert rows == [(1, 150, "Unknown")]


def test_top_hosts_does_not_merge_hosts_that_share_a_name(warehouse):
    for i in range(4):
        warehouse.add(id=str(i), host_id=str(i), host_name="Michael")
    for i in range(10, 13):
        warehouse.add(id=str(i), host_id="99", host_name="Sonder")
    warehouse.build()
    first = warehouse.query("SELECT host_name, properties_count FROM GOLD.top_hosts_metrics")[0]
    assert first == ("Sonder", 3)


def test_host_with_two_spellings_is_one_host(warehouse):
    warehouse.add(id="1", host_name="Ana")
    warehouse.add(id="2", host_name="Ana M.")
    warehouse.build()
    assert warehouse.query("SELECT count(*) FROM CORE.dim_hosts") == [(1,)]
    assert warehouse.query("SELECT properties_count FROM GOLD.top_hosts_metrics") == [(2,)]


def test_average_price_by_neighborhood(warehouse):
    warehouse.add(id="1", price="100")
    warehouse.add(id="2", price="200")
    warehouse.add(id="3", price="50", neighbourhood="Inwood")
    warehouse.build()
    rows = warehouse.query(
        "SELECT neighbourhood, avg_price, total_listings FROM GOLD.avg_price_neighborhood ORDER BY 1"
    )
    assert rows == [("Harlem", 150.0, 2), ("Inwood", 50.0, 1)]


def test_potential_revenue_by_room_type(warehouse):
    warehouse.add(id="1", price="100", availability_365="10")
    warehouse.add(id="2", price="50", availability_365="20")
    warehouse.build()
    rows = warehouse.query("SELECT room_type, potential_annual_revenue_total FROM GOLD.revenue_by_room_type")
    assert rows == [("Private room", 2000)]
