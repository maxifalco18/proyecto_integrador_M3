# Modelo de Datos (Snowflake)

## Estructura Dimensional (Esquema Estrella) en Capa CORE

### Diagrama ER
```mermaid
erDiagram
    FACT_LISTINGS_SNAPSHOT }|..|| DIM_LISTINGS : "describes"
    FACT_LISTINGS_SNAPSHOT }|..|| DIM_HOSTS : "owned_by"
    FACT_LISTINGS_SNAPSHOT }|..|| DIM_NEIGHBORHOODS : "located_in"

    DIM_LISTINGS {
        string listing_id PK
        string listing_name
        string room_type
    }
    DIM_HOSTS {
        string host_id PK
        string host_name
    }
    DIM_NEIGHBORHOODS {
        int neighborhood_sk PK
        string neighbourhood
        string neighbourhood_group
    }
    FACT_LISTINGS_SNAPSHOT {
        string listing_id FK
        string host_id FK
        int neighborhood_sk FK
        float price
        int availability_365
        date snapshot_date
    }
```

## Diccionario de Datos

### CAPA RAW
*   `airbnb_listings_raw`: Datos crudos del CSV. Todas las columnas como STRING.

### CAPA STAGING
*   `stg_listings`: Vista con casteos de tipo (INT, FLOAT, DATE) y limpieza de Nulos.

### CAPA CORE
*   `dim_listings`: Dimension de Propiedades. SCD Tipo 1 (Sobreescritura simple para MVP).
*   `dim_hosts`: Dimensión de Anfitriones.
*   `dim_neighborhoods`: Dimensión Geográfica normalizada.
*   `fact_listings_snapshot`: Tabla de hechos con el estado de cada propiedad (precio, disponibilidad) en la última carga. Se reconstruye en cada corrida: no guarda snapshots anteriores.

### CAPA GOLD
*   `avg_price_neighborhood`: Responde a "¿Precio promedio por barrio?".
*   `revenue_by_room_type`: Responde a "¿Qué tipo de habitación genera más revenue?".
*   `top_hosts_metrics`: Responde a "¿Quiénes son los hosts con más propiedades?".
