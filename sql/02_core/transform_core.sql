USE DATABASE AIRBNB_NYC_M3;
USE SCHEMA CORE;

-- ============================================================================
-- 1. DIMENSIONS
-- ============================================================================

CREATE OR REPLACE TABLE dim_listings AS
SELECT
    listing_id,
    listing_name,
    room_type,
    latitude,
    longitude,
    minimum_nights,
    CURRENT_TIMESTAMP() as _etl_loaded_at
FROM STAGING.stg_listings;

CREATE OR REPLACE TABLE dim_hosts AS
-- Una fila por anfitrión, aunque el nombre venga escrito de más de una forma
SELECT
    host_id,
    MAX(host_name) as host_name,
    CURRENT_TIMESTAMP() as _etl_loaded_at
FROM STAGING.stg_listings
GROUP BY host_id;

CREATE OR REPLACE TABLE dim_neighborhoods AS
SELECT DISTINCT
    DENSE_RANK() OVER (ORDER BY neighbourhood_group, neighbourhood) as neighborhood_sk,
    neighbourhood,
    neighbourhood_group,
    CURRENT_TIMESTAMP() as _etl_loaded_at
FROM STAGING.stg_listings;

-- ============================================================================
-- 2. FACTS
-- ============================================================================

CREATE OR REPLACE TABLE fact_listings_snapshot AS
SELECT
    l.listing_id,
    l.host_id,
    n.neighborhood_sk,
    l.price,
    l.availability_365,
    l.number_of_reviews_total,
    l.reviews_per_month,
    l.last_review_date,
    CURRENT_DATE() as snapshot_date
FROM STAGING.stg_listings l
JOIN dim_neighborhoods n 
    ON l.neighbourhood = n.neighbourhood 
    AND l.neighbourhood_group = n.neighbourhood_group;
