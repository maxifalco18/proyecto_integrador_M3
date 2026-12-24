"""Load the DAG with Airflow and check its structure."""

from pathlib import Path

import pytest

# Not just "airflow": the folder of the same name in this repo would match
pytest.importorskip("airflow.models")

DAGS = Path(__file__).resolve().parents[1] / "airflow" / "dags"


def test_dag_loads_and_runs_the_layers_in_order():
    from airflow.models import DagBag

    bag = DagBag(dag_folder=str(DAGS), include_examples=False)
    assert bag.import_errors == {}

    dag = bag.dags["m3_elt_pipeline"]
    downstream = {task.task_id: task.downstream_task_ids for task in dag.tasks}
    assert downstream == {
        "ingest_rates": {"upload_to_stage"},
        "ingest_neighborhoods": {"upload_to_stage"},
        "ingest_airbnb": {"upload_to_stage"},
        "upload_to_stage": {"load_staging"},
        "load_staging": {"transform_core"},
        "transform_core": {"build_gold"},
        "build_gold": set(),
    }
