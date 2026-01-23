# Runbook - Proyecto Integrador M3

## 1. Requisitos Previos
*   Docker & Docker Compose instalados.
*   Cuenta de Snowflake activa (con usuario, password, account, warehouse).
*   Git.

## 2. Setup Inicial
1.  Clonar el repositorio.
2.  Crear archivo `.env` en la raíz (ver `.env.example`, no incluido para seguridad) con credenciales.

## 3. Ejecutar Ingesta y Airflow (Local)
1.  Construir y levantar servicios:
    ```bash
    cd airflow
    docker-compose up -d --build
    ```
2.  Acceder a la UI de Airflow en `http://localhost:8080` (user/pass: `airflow`).
3.  Activar el DAG `m3_elt_pipeline`.

## 4. Configurar Conexión Snowflake
1.  En Airflow UI, ir a **Admin > Connections**.
2.  Editar `snowflake_default`:
    *   **Conn Type**: Snowflake
    *   **Host**: `<account>.snowflakecomputing.com`
    *   **Schema**: `RAW`
    *   **Login**: `<user>`
    *   **Password**: `<pass>`
    *   **Extra**: `{"warehouse": "COMPUTE_WH__M3", "database": "AIRBNB_NYC_M3", "role": "SYSADMIN"}`

## 5. Monitoreo y Logs
*   Verificar logs de cada tarea en la Grid View de Airflow.
*   Si la ingesta falla, verificar la salida del contenedor en `docker logs`.

## 6. Despliegue (CI/CD)
*   Cada push a `DEV` ejecuta tests automáticos en GitHub Actions.
*   Para pasar a producción: Crear PR de `DEV` a `main`.
