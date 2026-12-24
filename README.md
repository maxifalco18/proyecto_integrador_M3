# Airbnb NYC ELT — Airflow, Snowflake and SQL

[![CI](https://github.com/maxifalco18/proyecto_integrador_M3/actions/workflows/ci.yml/badge.svg)](https://github.com/maxifalco18/proyecto_integrador_M3/actions/workflows/ci.yml)
![Airflow](https://img.shields.io/badge/Airflow-2.8-017CEE?logo=apacheairflow&logoColor=white)
![Snowflake](https://img.shields.io/badge/Snowflake-SQL-29B5E8?logo=snowflake&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)

ELT pipeline that loads the Airbnb listings of New York City into Snowflake and answers questions such as which neighborhoods are the most expensive, which room types could earn the most and who the largest hosts are. Airflow runs every step, and the transformations are plain SQL.

> Portfolio project (Henry Data Engineering Bootcamp, Module 3). The design documents in `docs/` are in Spanish.

## Architecture

```mermaid
flowchart LR
    CSV["Airbnb CSV"] --> ING["Python ingestion<br/>(checks and downloads)"]
    API["Exchange rates API"] --> ING
    WEB["Neighborhoods<br/>(Wikipedia)"] --> ING
    ING -->|PUT| STG["Snowflake stages"]
    STG -->|COPY INTO| RAW[("RAW")]
    RAW --> STAGING[("STAGING<br/>types and nulls")]
    STAGING --> CORE[("CORE<br/>star schema")]
    CORE --> GOLD[("GOLD<br/>business questions")]
    AF[["Airflow in Docker"]] -.->|runs each step| ING
    AF -.-> GOLD
```

| Layer | Content |
|---|---|
| RAW | Data as it arrives, all listing columns as text |
| STAGING | `stg_listings`: typed columns and default values |
| CORE | `dim_listings`, `dim_hosts`, `dim_neighborhoods`, `fact_listings_snapshot` |
| GOLD | `avg_price_neighborhood`, `revenue_by_room_type`, `top_hosts_metrics` |

## Design decisions

- **Failures are visible.** The ingestion script ends with an error if a source is missing or comes back empty, so Airflow retries the task and marks it as failed.
- **Safe to run again.** There is one file per source and day, and every table is rebuilt from the stages.
- **Hosts are counted by id, not by name.** Many different hosts share a first name. Grouping by name would add up their listings and show a host that does not exist.
- **Pinned Airflow image.** Dependencies are installed with Airflow's own constraints file, because an unpinned provider upgrades Airflow inside the image.

## Run it

You need Docker and a Snowflake account.

1. Copy `.env.example` to `.env` and fill it in.
2. Download `AB_NYC_2019.csv` (Kaggle, "New York City Airbnb Open Data") into `data/`.
3. Run `sql/setup/00_init.sql` once in Snowflake. It creates the warehouse, the database and the stages, and **replaces them if they already exist**.
4. Start Airflow and turn on the DAG `m3_elt_pipeline` at <http://localhost:8080> (user and password: `airflow`):

   ```bash
   docker compose --env-file .env -f airflow/docker-compose.yml up -d --build
   ```

## Tests

```bash
pip install -r requirements-dev.txt
ruff check .
pytest -v
```

| Checked in CI | How |
|---|---|
| Ingestion | Unit tests with canned responses, including empty sources and exit codes |
| SQL | The scripts are translated from Snowflake to DuckDB and run against small datasets |
| DAG | Loaded with Airflow 2.8.0, checking the order of the tasks |

`PUT` and `COPY INTO` are not covered: they need a real Snowflake account.

## Known limits

- Exchange rates and neighborhoods are loaded into RAW, but no model uses them yet.
- `fact_listings_snapshot` keeps only the latest load, not the history.
- Potential revenue is price × available days. It is an upper bound, not actual income.

## License

[MIT](LICENSE)
