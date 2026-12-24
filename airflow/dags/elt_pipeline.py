"""Daily ELT: extract the sources, upload them to Snowflake and rebuild each layer with SQL."""

import os
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator

DATA_DIR = Path("/opt/airflow/data")
AIRBNB_CSV = DATA_DIR / "AB_NYC_2019.csv"
INGEST = "python /opt/airflow/src/ingestion/ingest.py"
STAGES = {".csv": "@RAW.my_internal_stage", ".json": "@RAW.json_stage"}


def upload_to_stage() -> None:
    """PUT the Airbnb file and everything under data/raw into the Snowflake stages."""
    import snowflake.connector  # imported here to keep DAG parsing fast

    raw_files = [f for f in sorted((DATA_DIR / "raw").rglob("*")) if f.suffix in STAGES]
    with closing(
        snowflake.connector.connect(
            user=os.environ["SNOWFLAKE_USER"],
            password=os.environ["SNOWFLAKE_PASSWORD"],
            account=os.environ["SNOWFLAKE_ACCOUNT"],
            warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
            database=os.environ["SNOWFLAKE_DATABASE"],
            schema=os.environ["SNOWFLAKE_SCHEMA"],
            role=os.environ["SNOWFLAKE_ROLE"],
        )
    ) as conn:
        for file in [AIRBNB_CSV, *raw_files]:
            print(f"Uploading {file}")
            conn.cursor().execute(
                f"PUT 'file://{file}' {STAGES[file.suffix]} AUTO_COMPRESS=TRUE OVERWRITE=TRUE"
            )


with DAG(
    "m3_elt_pipeline",
    description="Airbnb NYC: ingestion, load into Snowflake and SQL transformations",
    schedule="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    max_active_runs=1,  # every run rebuilds the same tables
    default_args={"owner": "airflow", "retries": 1, "retry_delay": timedelta(minutes=5)},
    template_searchpath=["/opt/airflow/sql"],
) as dag:
    ingest = [
        BashOperator(task_id="ingest_rates", bash_command=f"{INGEST} --source rates"),
        BashOperator(task_id="ingest_neighborhoods", bash_command=f"{INGEST} --source neighborhoods"),
        BashOperator(task_id="ingest_airbnb", bash_command=f"{INGEST} --source airbnb --path {AIRBNB_CSV}"),
    ]
    upload = PythonOperator(task_id="upload_to_stage", python_callable=upload_to_stage)
    load_staging, transform_core, build_gold = (
        SQLExecuteQueryOperator(
            task_id=task_id, conn_id="snowflake_default", sql=sql, split_statements=True
        )
        for task_id, sql in (
            ("load_staging", "01_staging/load_staging.sql"),
            ("transform_core", "02_core/transform_core.sql"),
            ("build_gold", "03_gold/business_metrics.sql"),
        )
    )

    ingest >> upload >> load_staging >> transform_core >> build_gold
