# Guía Manual de Setup en Snowflake

Sigue estos pasos para configurar tu entorno de Snowflake y crear las tablas necesarias.

## Paso 1: Configuración Inicial (Worksheet)
Abre un nuevo Worksheet en Snowsight y ejecuta el siguiente bloque para crear el Warehouse, la Base de Datos y los Esquemas.

```sql
-- Ejecutar en Snowflake (Worksheet)
USE ROLE SYSADMIN;

-- 1. Crear Warehouse
CREATE OR REPLACE WAREHOUSE COMPUTE_WH__M3
    WITH WAREHOUSE_SIZE = 'X-SMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE;

-- 2. Crear Base de Datos
CREATE OR REPLACE DATABASE AIRBNB_NYC_M3;
USE DATABASE AIRBNB_NYC_M3;

-- 3. Crear Esquemas (Capas)
CREATE OR REPLACE SCHEMA RAW;
CREATE OR REPLACE SCHEMA STAGING;
CREATE OR REPLACE SCHEMA CORE;
CREATE OR REPLACE SCHEMA GOLD;

-- 4. Crear Stages para carga de archivos
USE SCHEMA RAW;
CREATE OR REPLACE STAGE my_internal_stage
    FILE_FORMAT = (TYPE = 'CSV' FIELD_OPTIONALLY_ENCLOSED_BY = '"' SKIP_HEADER = 1);
    
CREATE OR REPLACE STAGE json_stage
    FILE_FORMAT = (TYPE = 'JSON' STRIP_OUTER_ARRAY = TRUE);
```

## Paso 2: Crear Tablas RAW y STAGING
Una vez configurado el entorno, crea las tablas donde aterrizarán los datos y las vistas de limpieza.

```sql
USE DATABASE AIRBNB_NYC_M3;

-- Tablas RAW (Datos crudos como strings)
CREATE OR REPLACE TABLE RAW.airbnb_listings_raw (
    id STRING,
    name STRING,
    host_id STRING,
    host_name STRING,
    neighbourhood_group STRING,
    neighbourhood STRING,
    latitude STRING,
    longitude STRING,
    room_type STRING,
    price STRING,
    minimum_nights STRING,
    number_of_reviews STRING,
    last_review STRING,
    reviews_per_month STRING,
    calculated_host_listings_count STRING,
    availability_365 STRING,
    _ingestion_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

CREATE OR REPLACE TABLE RAW.exchange_rates_raw (
    data VARIANT,
    _ingestion_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Vistas STAGING (Cast de tipos)
CREATE OR REPLACE VIEW STAGING.stg_listings AS
SELECT
    TRY_TO_NUMBER(id) as listing_id,
    COALESCE(name, 'Unknown') as listing_name,
    TRY_TO_NUMBER(host_id) as host_id,
    COALESCE(host_name, 'Unknown') as host_name,
    neighbourhood_group,
    neighbourhood,
    TRY_TO_DOUBLE(latitude) as latitude,
    TRY_TO_DOUBLE(longitude) as longitude,
    room_type,
    TRY_TO_NUMBER(price) as price,
    TRY_TO_NUMBER(minimum_nights) as minimum_nights,
    TRY_TO_NUMBER(number_of_reviews) as number_of_reviews_total,
    TRY_TO_DATE(last_review) as last_review_date,
    TRY_TO_DOUBLE(reviews_per_month) as reviews_per_month,
    TRY_TO_NUMBER(availability_365) as availability_365
FROM RAW.airbnb_listings_raw
WHERE listing_id IS NOT NULL;
```

## Paso 3: Crear Tablas CORE (Modelo Dimensional)
Ejecuta esto para definir tus Dimensiones y Hechos vacíos (listos para recibir datos).

```sql
USE DATABASE AIRBNB_NYC_M3;
USE SCHEMA CORE;

-- Dimension: Listings (Propiedades)
CREATE OR REPLACE TABLE dim_listings (
    listing_id NUMBER,
    listing_name STRING,
    room_type STRING,
    latitude FLOAT,
    longitude FLOAT,
    minimum_nights NUMBER,
    _etl_loaded_at TIMESTAMP_NTZ
);

-- Dimension: Hosts (Anfitriones)
CREATE OR REPLACE TABLE dim_hosts (
    host_id NUMBER,
    host_name STRING,
    _etl_loaded_at TIMESTAMP_NTZ
);

-- Dimension: Neighborhoods (Barrios)
CREATE OR REPLACE TABLE dim_neighborhoods (
    neighborhood_sk NUMBER,
    neighbourhood STRING,
    neighbourhood_group STRING,
    _etl_loaded_at TIMESTAMP_NTZ
);

-- Fact: Listings Snapshot (Hechos mensuales/diarios)
CREATE OR REPLACE TABLE fact_listings_snapshot (
    listing_id NUMBER,
    host_id NUMBER,
    neighborhood_sk NUMBER,
    price NUMBER,
    availability_365 NUMBER,
    number_of_reviews_total NUMBER,
    reviews_per_month FLOAT,
    last_review_date DATE,
    snapshot_date DATE
);
```

> **Nota**: `sql/02_core/transform_core.sql` contiene la lógica para *poblar* estas tablas usando `INSERT INTO ... SELECT` o `CREATE OR REPLACE TABLE ... AS SELECT`. Si corres ese archivo tal cual, intentará crear y llenar las tablas al mismo tiempo. Para configurar la estructura vacía, usa el código de arriba.

## Paso 4: Crear Tablas GOLD (KPIs)
Ejecuta el contenido de `sql/03_gold/business_metrics.sql` para crear las tablas de reporte.

## Paso 5: Cargar Datos Reales
Para poblar la tabla `RAW.airbnb_listings_raw` con el archivo CSV (`AB_NYC_2019.csv`):

### Opción A: Usando la Interfaz Web (Snowsight) - Recomendado
1.  Ve al menú **Data** -> **Databases**.
2.  Navega a `AIRBNB_NYC_M3` -> `RAW` -> **Stages**.
3.  Selecciona `MY_INTERNAL_STAGE`.
4.  Haz clic en el botón **+ Files** (arriba a la derecha).
5.  Arrastra tu archivo `AB_NYC_2019.csv` y súbelo.

### Opción B: Ejecutando la Carga (SQL)
Una vez el archivo esté en el Stage, ejecuta este comando en tu Worksheet para copiar los datos a la tabla:

```sql
USE SCHEMA RAW;

-- Verifica que el archivo esté ahí
LIST @my_internal_stage;

-- Carga los datos (Especificando columnas para ingorar _ingestion_timestamp)
COPY INTO RAW.airbnb_listings_raw (
    id,
    name,
    host_id,
    host_name,
    neighbourhood_group,
    neighbourhood,
    latitude,
    longitude,
    room_type,
    price,
    minimum_nights,
    number_of_reviews,
    last_review,
    reviews_per_month,
    calculated_host_listings_count,
    availability_365
)
FROM @my_internal_stage/AB_NYC_2019.csv
FILE_FORMAT = (
    TYPE = 'CSV' 
    FIELD_OPTIONALLY_ENCLOSED_BY = '"' 
    SKIP_HEADER = 1 
    NULL_IF = ('', 'NULL')
    ERROR_ON_COLUMN_COUNT_MISMATCH = FALSE 
)
ON_ERROR = 'CONTINUE'; 
```
> **Nota**: Se listan explícitamente las columnas porque la tabla tiene una columna extra (`_ingestion_timestamp`) que se autocompleta.


### Verificación
Comprueba que los datos cargaron:
```sql
SELECT COUNT(*) FROM RAW.airbnb_listings_raw;
SELECT * FROM RAW.airbnb_listings_raw LIMIT 10;
```
