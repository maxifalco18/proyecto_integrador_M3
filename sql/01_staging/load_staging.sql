USE DATABASE AIRBNB_NYC_M3;

-- ============================================================================
-- 1. TABLAS RAW (Extracción)
-- ============================================================================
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

-- Ejemplo para Datos JSON de API
-- Datos JSON (Tasas de Cambio)
CREATE OR REPLACE TABLE RAW.exchange_rates_raw (
    data VARIANT,
    _ingestion_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Datos de Scraping (Barrios)
CREATE OR REPLACE TABLE RAW.neighborhoods_raw (
    borough STRING,
    neighborhood STRING,
    _ingestion_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ============================================================================
-- 2. CARGA DE DATOS (Carga Real)
-- ============================================================================
COPY INTO RAW.airbnb_listings_raw (
    id, name, host_id, host_name, neighbourhood_group, neighbourhood, 
    latitude, longitude, room_type, price, minimum_nights, 
    number_of_reviews, last_review, reviews_per_month, 
    calculated_host_listings_count, availability_365
)
FROM @RAW.my_internal_stage/AB_NYC_2019.csv
FILE_FORMAT = (TYPE = 'CSV' FIELD_OPTIONALLY_ENCLOSED_BY = '"' SKIP_HEADER = 1 NULL_IF = ('', 'NULL') ERROR_ON_COLUMN_COUNT_MISMATCH = FALSE)
ON_ERROR = 'CONTINUE';

COPY INTO RAW.neighborhoods_raw (borough, neighborhood)
FROM @RAW.my_internal_stage/neighborhoods_wiki 
FILE_FORMAT = (TYPE = 'CSV' FIELD_OPTIONALLY_ENCLOSED_BY = '"' SKIP_HEADER = 1)
PATTERN = '.*neighborhoods_wiki_.*[.]csv';

COPY INTO RAW.exchange_rates_raw (data)
FROM @RAW.json_stage/exchange_rates 
FILE_FORMAT = (TYPE = 'JSON' STRIP_OUTER_ARRAY = TRUE)
PATTERN = '.*exchange_rates_.*[.]json';


-- ============================================================================
-- 3. VISTAS DE STAGING (Transformación - Limpieza y Casteo)
-- ============================================================================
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
WHERE listing_id IS NOT NULL; -- Filtrar registros incorrectos
