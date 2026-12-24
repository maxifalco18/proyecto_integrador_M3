# Lecciones Aprendidas: Integración Airflow + Snowflake en Docker

Este documento resume los desafíos encontrados y las prácticas correctas (Best Practices) para configurar un entorno de Airflow en Docker que conecta con Snowflake, basado en la experiencia de depuración del Proyecto M3.

## 1. Conexión a Snowflake (Airflow Connection)

### El Problema
Configurar la conexión usando el formato URI estándar (`snowflake://user:pass@account/db...`) en `docker-compose.yml` es propenso a errores, especialmente con los identificadores de cuenta de Snowflake modernos (que pueden contener puntos o guiones).
- **Error observado:** `ProgrammingError: 251001: Account must be specified`.
- **Causa:** La librería de conexión a veces malinterpreta el segmento "host" de la URI como el "account", o viceversa, y no extrae correctamente los parámetros necesarios.

### La Solución Correcta
Utilizar el formato **JSON** para definir la conexión en las variables de entorno. Esto es explícito y menos ambiguo.

**En `docker-compose.yml`:**
```yaml
environment:
  # NOTA: Usar comillas simples para envolver todo el JSON y escapar las comillas dobles internas.
  - AIRFLOW_CONN_SNOWFLAKE_DEFAULT='{"conn_type": "snowflake", "login": "${SNOWFLAKE_USER}", "password": "${SNOWFLAKE_PASSWORD}", "schema": "${SNOWFLAKE_SCHEMA}", "extra": {"account": "${SNOWFLAKE_ACCOUNT}", "warehouse": "${SNOWFLAKE_WAREHOUSE}", "database": "${SNOWFLAKE_DATABASE}", "role": "${SNOWFLAKE_ROLE}"}}'
```

## 2. Formato del Identificador de Cuenta (Account ID)

### El Problema
Al usar el identificador de "Organización.Cuenta" (ej: `ORGANIZACION.CUENTA`) con un punto, el driver de Python puede generar una URL incorrecta para la validación SSL (`...snowflakecomputing.com`).
- **Error observado:** `OperationalError: ... Certificate subject name does not match target host name`.

### La Solución Correcta
Reemplazar el punto (`.`) por un guion (`-`) en el identificador de la cuenta al definirlo en las variables de entorno, especialmente para la construcción de la URL de conexión.
- **Correcto:** `ORGANIZACION-CUENTA`
- **Incorrecto:** `ORGANIZACION.CUENTA`

## 3. Uso de Archivos SQL en DAGs

### El Problema
Al referenciar archivos SQL en los operadores (ej: `SnowflakeOperator`), usar rutas absolutas dentro del contenedor (ej: `/opt/airflow/sql/...`) falla si Airflow intenta renderizarlos como templates Jinja y no están en el `searchpath`.
- **Error observado:** `TemplateNotFound: /opt/airflow/sql/01_staging/load_staging.sql`.

### La Solución Correcta
1. **Definir `template_searchpath`** en los argumentos del DAG.
2. **Usar rutas relativas** a ese searchpath en los operadores.

**Código del DAG:**
```python
with DAG(
    'mi_pipeline',
    # ...
    # Indicar a Airflow dónde buscar los archivos SQL
    template_searchpath=['/opt/airflow/sql'],
) as dag:

    tarea = SnowflakeOperator(
        # ...
        # Referencia relativa, NO absoluta
        sql='01_staging/load_staging.sql', 
    )
```

## 4. Obtención de Credenciales en PythonOperator

### El Problema
Al usar `BaseHook.get_connection` dentro de una función Python, si la conexión depende de variables de entorno complejas o mal formadas, puede devolver valores vacíos para ciertos campos (como `schema` o `db`) si no se parsean perfecto.

### La Solución Correcta
Si ya tienes las variables de entorno inyectadas en el contenedor (como `SNOWFLAKE_USER`, etc.), es más robusto y directo leerlas usando `os.getenv()` para tareas de Python puro que requieren construir su propia conexión (ej: usando `snowflake.connector`).

```python
import os
ctx = snowflake.connector.connect(
    user=os.getenv('SNOWFLAKE_USER'),
    account=os.getenv('SNOWFLAKE_ACCOUNT'),
    # ...
)
```

## 5. Versiones de los Providers en la Imagen de Airflow

### El Problema
Instalar `apache-airflow-providers-snowflake` sin versión sobre `apache/airflow:2.8.0` hace que pip elija el provider más nuevo, que pide un Airflow más nuevo, y termina actualizando Airflow dentro de la imagen.

### La Solución Correcta
Instalar con el archivo de constraints de la misma versión de Airflow y fijar `apache-airflow==2.8.0` en el mismo comando (ver `airflow/Dockerfile`).

## 6. Errores que Parecen Éxitos

### El Problema
El script de ingesta capturaba las excepciones, las escribía en el log y terminaba con código 0. Airflow marcaba la tarea en verde aunque no hubiera descargado nada.

### La Solución Correcta
Dejar que la excepción termine el proceso. El código de salida distinto de 0 hace fallar la tarea y activa los reintentos.
