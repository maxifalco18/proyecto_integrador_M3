from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
import sys
import os

# Agregar src al path para importar el módulo de ingesta si es necesario
# Alternativamente, lo ejecutamos como script usando BashOperator o PythonOperator llamando a main
sys.path.append('/opt/airflow/src')

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'm3_elt_pipeline',
    default_args=default_args,
    description='Pipeline ELT para Proyecto M3: Ingesta -> Snowflake',
    schedule_interval=timedelta(days=1),
    start_date=datetime(2024, 1, 1),
    catchup=False,
) as dag:

    # 1. Tareas de Ingesta (Ejecución simulada vía wrapper PythonOperator)
    def run_ingestion(source, **kwargs):
        # Invocamos la lógica del script directamente o vía subprocess
        # Aquí asumimos que el script es lo suficientemente robusto para ser importado o ejecutado
        import subprocess
        cmd = ["python", "/opt/airflow/src/ingestion/ingest.py", "--source", source]
        if source == 'airbnb':
            # Asumiendo una ruta por defecto para automatización o pasada vía conf
            cmd.extend(["--path", "/opt/airflow/data/AB_NYC_dummy.csv"])
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"Fallo en la ingesta: {result.stderr}")
        print(result.stdout)

    ingest_rates = PythonOperator(
        task_id='ingest_rates',
        python_callable=run_ingestion,
        op_kwargs={'source': 'rates'},
    )

    ingest_neighborhoods = PythonOperator(
        task_id='ingest_neighborhoods',
        python_callable=run_ingestion,
        op_kwargs={'source': 'neighborhoods'},
    )
    
    ingest_airbnb = PythonOperator(
        task_id='ingest_airbnb',
        python_callable=run_ingestion,
        op_kwargs={'source': 'airbnb'},
    )

    # 2. Setup de Base de Datos y Carga (Stage -> Raw -> Staging)
    # Nota: 'setup/00_init.sql' usualmente se corre una vez manualmente, pero podemos incluir partes idempotentes aquí
    
    load_staging = SnowflakeOperator(
        task_id='load_staging',
        snowflake_conn_id='snowflake_default',
        sql='/opt/airflow/sql/01_staging/load_staging.sql', # Ruta dentro del contenedor Docker
    )

    # 3. Transformación Core
    transform_core = SnowflakeOperator(
        task_id='transform_core',
        snowflake_conn_id='snowflake_default',
        sql='/opt/airflow/sql/02_core/transform_core.sql',
    )

    # 4. Construcción Gold
    build_gold = SnowflakeOperator(
        task_id='build_gold',
        snowflake_conn_id='snowflake_default',
        sql='/opt/airflow/sql/03_gold/business_metrics.sql',
    )

    # Dependencias
    [ingest_rates, ingest_neighborhoods, ingest_airbnb] >> load_staging >> transform_core >> build_gold
