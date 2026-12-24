USE DATABASE AIRBNB_NYC_M3;
USE SCHEMA GOLD;

-- ============================================================================
-- 1. PREGUNTA: Precio promedio por barrio y distrito
-- ============================================================================
CREATE OR REPLACE TABLE avg_price_neighborhood AS
SELECT
    d.neighbourhood_group,
    d.neighbourhood,
    ROUND(AVG(f.price), 2) as avg_price,
    COUNT(f.listing_id) as total_listings,
    MAX(f.price) as max_price,
    MIN(f.price) as min_price
FROM CORE.fact_listings_snapshot f
JOIN CORE.dim_neighborhoods d ON f.neighborhood_sk = d.neighborhood_sk
GROUP BY 1, 2
ORDER BY 1, 3 DESC;

-- ============================================================================
-- 2. PREGUNTA: Revenue estimado por tipo de habitación
-- (Supuesto: Revenue Estimado = Precio * (Reviews por Mes * 12) * Constante de Ocupación)
-- Simplificación para el ejercicio: Revenue = Precio * Disponibilidad (como proxy de potencial) o simplemente Precio.
-- Usaremos: Precio Promedio * Disponibilidad Promedio
-- ============================================================================
CREATE OR REPLACE TABLE revenue_by_room_type AS
SELECT
    l.room_type,
    ROUND(AVG(f.price), 2) as avg_price,
    ROUND(AVG(f.availability_365), 0) as avg_availability,
    ROUND(SUM(f.price * f.availability_365), 2) as potential_annual_revenue_total
FROM CORE.fact_listings_snapshot f
JOIN CORE.dim_listings l ON f.listing_id = l.listing_id
GROUP BY 1
ORDER BY 4 DESC;

-- ============================================================================
-- 3. PREGUNTA: Hosts con más propiedades
-- Se agrupa por host_id: hay muchos anfitriones distintos que comparten nombre.
-- ============================================================================
CREATE OR REPLACE TABLE top_hosts_metrics AS
SELECT
    h.host_id,
    h.host_name,
    COUNT(DISTINCT f.listing_id) as properties_count,
    ROUND(AVG(f.price), 2) as avg_price_portfolio
FROM CORE.fact_listings_snapshot f
JOIN CORE.dim_hosts h ON f.host_id = h.host_id
GROUP BY 1, 2
ORDER BY 3 DESC, 1
LIMIT 10;
