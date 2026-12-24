# Definición de Capas del Data Warehouse

Este documento define la estructura de capas dentro de **Snowflake**, sus responsabilidades y contratos de datos.

## 1. RAW (Bronze) Layer
*   **Propósito**: Almacenar datos crudos tal cual llegan de la fuente ("As-is"). Inmutabilidad histórica.
*   **Formato de Archivo (Stage)**: CSV, JSON, Parquet.
*   **Tablas (Snowflake)**: Tablas con columna `VARIANT` (para JSON) o string completos para minimizar fallos de carga inicial.
*   **Metadata**: `_ingestion_timestamp`.
*   **Estrategia de Carga**: se reconstruye en cada corrida a partir de los archivos del stage, que conserva un archivo por fuente y día.

## 2. STAGING (Silver - Step 1) Layer
*   **Propósito**: Limpieza inicial, tipado y estandarización de nombres.
*   **Transformaciones**:
    *   Casteo de tipos (String -> Date, String -> Int).
    *   Manejo de valores nulos (default values).
    *   Normalización de nombres de columnas (`snake_case`).
    *   Eliminación de duplicados técnicos (filas idénticas de la misma carga).
*   **Contrato**: Los datos aquí ya son consultables con SQL estándar, pero sin lógica de negocio compleja.

## 3. CORE (Silver - Step 2 / DimModel) Layer
*   **Propósito**: Modelo de Entidad-Relación limpio y enriquecido.
*   **Estructura**: Modelo Dimensional (Esquema Estrella/Copo de Nieve).
    *   **Dimensiones**: `dim_hosts`, `dim_neighborhoods`, `dim_dates`.
    *   **Hechos**: `fact_listings`, `fact_reviews`.
*   **Transformaciones**:
    *   Cruces (Joins) para enriquecer datos.
    *   Reglas de negocio (e.g., categorización de precios, flags de disponibilidad).
    *   Integridad referencial (Surrogate Keys).

## 4. GOLD (Analytics) Layer
*   **Propósito**: Tablas agregadas listas para consumo directo (Pre-computadas). Responden preguntas específicas.
*   **Estructura**: Tablas anchas ("One Big Table") o Datamarts específicos.
*   **Ejemplos**:
    *   `mart_neighborhood_metrics`: Precio promedio, total listings, ocupación por barrio.
    *   `mart_price_trends`: Evolución temporal de precios y reviews.
*   **Contrato**: Optimizado para lectura rápida. Listas para conectar a Dashboard o Notebook.
