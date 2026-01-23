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
    template_searchpath=['/opt/airflow/sql'] # Agregado para que encuentre los archivos SQL
) as dag:

    # 1. Tareas de Ingesta (Ejecución simulada vía wrapper PythonOperator)
    def run_ingestion(source, **kwargs):
        # Invocamos la lógica del script directamente o vía subprocess
        import subprocess
        # Nota: El path real debe estar disponible en el volumen montado o ser descargado
        # Para el caso de Airbnb, asumiremos que el archivo real se coloca en data/raw manualmente o vía otro proceso
        # Si se requiere descarga automática, el script ingest.py debería manejarlo.
        cmd = ["python", "/opt/airflow/src/ingestion/ingest.py", "--source", source]
        
        # Si quisiéramos pasar el archivo real montado:
        if source == 'airbnb':
             cmd.extend(["--path", "/opt/airflow/data/AB_NYC_2019.csv"])
        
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
    
    # 1.5 Subir archivo a Snowflake Stage (Bridge: Local -> Cloud)
    def upload_to_snowflake(**kwargs):
        import snowflake.connector
        import os
        from airflow.hooks.base import BaseHook
        
        # Obtener credenciales desde variables de entorno (más robusto para este setup)
        # conn = BaseHook.get_connection('snowflake_default') # Parsing URI is tricky for DB/Schema
        
        ctx = snowflake.connector.connect(
            user=os.getenv('SNOWFLAKE_USER'),
            password=os.getenv('SNOWFLAKE_PASSWORD'),
            account=os.getenv('SNOWFLAKE_ACCOUNT'),
            warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
            database=os.getenv('SNOWFLAKE_DATABASE'),
            schema=os.getenv('SNOWFLAKE_SCHEMA'),
            role=os.getenv('SNOWFLAKE_ROLE')
        )
        
        # Ejecutar PUT command para cada archivo generado
        # Iteramos sobre los directorios de data/raw para encontrar lo nuevo
        base_path = '/opt/airflow/data/raw'
        
        # 1. Archivo Principal Airbnb (Estático por ahora, o dinámico si se ingesta)
        # Asumiendo estático para el dataset principal basado en el flujo actual
        file_path = '/opt/airflow/data/AB_NYC_2019.csv'
        if os.path.exists(file_path):
             sql = f"PUT 'file://{file_path}' @RAW.my_internal_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE"
             print(f"Uploading Main: {sql}")
             ctx.cursor().execute(sql)
             
        # 2. Subir Archivos Dinámicos Ingestados (Tasas, Barrios)
        # Recorremos recursivamente data/raw
        for root, dirs, files in os.walk(base_path):
            for file in files:
                full_path = os.path.join(root, file)
                
                # Lógica para determinar el stage
                if file.endswith('.csv'):
                    stage = '@RAW.my_internal_stage'
                elif file.endswith('.json'):
                    stage = '@RAW.json_stage'
                else:
                    continue
                
                # PUT
                sql = f"PUT 'file://{full_path}' {stage} AUTO_COMPRESS=TRUE OVERWRITE=TRUE"
                print(f"Uploading {file}: {sql}")
                ctx.cursor().execute(sql)
                
        ctx.close()

    upload_stage = PythonOperator(
        task_id='upload_to_stage',
        python_callable=upload_to_snowflake,
    )

    # 2. Setup de Base de Datos y Carga (Stage -> Raw -> Staging)
    # Nota: 'setup/00_init.sql' usualmente se corre una vez manualmente, pero podemos incluir partes idempotentes aquí
    
    load_staging = SnowflakeOperator(
        task_id='load_staging',
        snowflake_conn_id='snowflake_default',
        sql='01_staging/load_staging.sql', # Ruta relativa al template_searchpath
    )

    # 3. Transformación Core
    transform_core = SnowflakeOperator(
        task_id='transform_core',
        snowflake_conn_id='snowflake_default',
        sql='02_core/transform_core.sql',
    )

    # 4. Construcción Gold
    build_gold = SnowflakeOperator(
        task_id='build_gold',
        snowflake_conn_id='snowflake_default',
        sql='03_gold/business_metrics.sql',
    )

    # Dependencias
    # ingest_airbnb (Dummy/Real) -> upload_stage -> load_staging
    [ingest_rates, ingest_neighborhoods, ingest_airbnb] >> upload_stage >> load_staging >> transform_core >> build_gold
