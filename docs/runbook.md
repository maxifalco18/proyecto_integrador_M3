# Runbook - Proyecto Integrador M3

## 1. Requisitos Previos
*   Docker & Docker Compose instalados.
*   Cuenta de Snowflake activa (con usuario, password, account, warehouse).
*   Git.

## 2. Setup Inicial
1.  Clonar el repositorio.
2.  Copiar `.env.example` a `.env` y completarlo.
3.  Descargar `AB_NYC_2019.csv` (Kaggle, "New York City Airbnb Open Data") en `data/`.
4.  Ejecutar una vez `sql/setup/00_init.sql` en Snowflake. Atención: usa `CREATE OR REPLACE` y borra lo que haya.

## 3. Ejecutar Ingesta y Airflow (Local)
1.  Construir y levantar servicios:
    ```bash
    docker compose --env-file .env -f airflow/docker-compose.yml up -d --build
    ```
2.  Acceder a la UI de Airflow en `http://localhost:8080` (user/pass: `airflow`).
3.  Activar el DAG `m3_elt_pipeline`.

## 4. Conexión a Snowflake
No hay que crearla a mano: `docker-compose.yml` arma `snowflake_default` con los valores de `.env`.

## 5. Monitoreo y Logs
*   Verificar logs de cada tarea en la Grid View de Airflow.
*   Si la ingesta falla, verificar la salida del contenedor en `docker logs`.

## 6. Despliegue (CI/CD)
*   Cada pull request y cada push a `main` ejecutan lint y tests en GitHub Actions.
