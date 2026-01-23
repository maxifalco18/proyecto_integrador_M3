USE DATABASE AIRBNB_NYC_M3;

-- ============================================================================
-- 1. RAW TABLES (Extract)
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

-- Example for API JSON Data
CREATE OR REPLACE TABLE RAW.exchange_rates_raw (
    data VARIANT,
    _ingestion_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ============================================================================
-- 2. LOADING DATA (Example commands - run after modifying paths)
-- ============================================================================
-- COPY INTO RAW.airbnb_listings_raw FROM @RAW.my_internal_stage/airbnb_data.csv;
-- COPY INTO RAW.exchange_rates_raw FROM @RAW.json_stage/rates.json;


-- ============================================================================
-- 3. STAGING VIEWS (Transform - Clean & Type Cast)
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
WHERE listing_id IS NOT NULL; -- Filter bad records
