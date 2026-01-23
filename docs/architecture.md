# Documento de Arquitectura - Proyecto Integrador M3

## 1. Objetivo del Proyecto
Diseñar e implementar un pipeline **ELT (Extract, Load, Transform)** escalable y contenerizado para la ingesta, procesamiento y análisis de datos del mercado inmobiliario (Airbnb) en NYC. El sistema debe responder preguntas de negocio sobre precios, disponibilidad y tendencias, integrando fuentes estáticas (CSV) y dinámicas (APIs/Scraping).

## 2. Descripción del Pipeline ELT

El flujo de datos sigue un enfoque **ELT Batch**:

1.  **Extract (Extracción)**:
    *   Scripts en **Python** extraen datos de fuentes heterogéneas.
    *   Fuentes: `AB_NYC.csv` (Local/Cloud Storage), APIs Públicas (ej. tasas de cambio), y Web Scraping.
    *   Los datos se extraen "as-is" y se guardan temporalmente.

2.  **Load (Carga)**:
    *   **Load to Raw**: Los datos extraídos se almacenan en una capa de almacenamiento intermedio (Data Lake / Blob Storage / Local `data/raw`) en formatos estándar (CSV/JSON/Parquet) particionados por `source/date`.
    *   **Load to DWH**: Snowflake ingesta estos archivos desde el Stage externo hacia tablas `RAW` dentro del DWH.

3.  **Transform (Transformación)**:
    *   Ejecución de transformaciones dentro de **Snowflake** utilizando **SQL**.
    *   Movimiento de datos entre capas: `RAW` -> `STAGING` -> `CORE` -> `GOLD`.
    *   Orquestado por **Apache Airflow**.

## 3. Diagrama de Arquitectura
*(Ver `docs/architecture.mmd` para el diagrama visual detallado)*

**Flujo de Alto Nivel:**
`Fuente (API/CSV)` -> `Python (Docker)` -> `Raw Storage (JSON/CSV)` -> `Snowflake (Raw -> Staging -> Core -> Gold)` -> `Dashboard/Jupyter`

## 4. Stack Tecnológico y Justificación

| Herramienta | Rol | Justificación |
| :--- | :--- | :--- |
| **Snowflake** | Data Warehouse | Separación de cómputo/almacenamiento, soporte nativo de JSON (VARIANT), escalabilidad automática para cargas batch. |
| **Python 3.10+** | Extracción | Librerías robustas (`requests`, `pandas`, `beautifulsoup4`), fácil integración con APIs y manejo de excepciones. |
| **Docker** | Contenerización | Garantiza reproducibilidad del entorno (dependencias, versiones OS) en cualquier infraestructura (Local/Cloud). |
| **Apache Airflow** | Orquestación | Manejo de dependencias (DAGs), reintentos, logs centralizados y scheduling flexible. Estándar de la industria. |
| **GitHub Actions** | CI/CD | Automatización de testing y despliegue. Integración nativa con el repositorio de código. |

## 5. Análisis de Fuentes y Preguntas de Negocio

### Fuentes Identificadas
1.  **Airbnb NYC Data (`AB_NYC.csv`)**: Datos históricos de alojamientos, precios y reviews.
2.  **Fuente Externa (API)** (Propuesta): API de Cotización de Moneda (ej. USD a EUR/ARS) para normalizar análisis financiero.
3.  **Fuente Externa (Scraping)** (Propuesta): Datos enriquecidos de barrios de NYC (Wikivoyage o similar) para categorizar zonas turísticas vs. residenciales.

### Mapeo a Preguntas de Negocio

| Pregunta de Negocio | Dataset (Capa Gold) | Campos Clave |
| :--- | :--- | :--- |
| ¿Precio promedio por barrio/distrito? | `gold.avg_price_neighborhood` | `neighbourhood_group`, `neighbourhood`, `price` |
| ¿Tipo de habitación con mayor revenue? | `gold.revenue_by_room_type` | `room_type`, `price`, `availability_365` |
| ¿Relación disponibilidad vs. reseñas? | `gold.availability_vs_reviews` | `availability_365`, `number_of_reviews` |
| ¿Top hosts con más propiedades? | `gold.top_hosts_metrics` | `host_id`, `calculated_host_listings_count` |

## 6. Supuestos y Riesgos
*   **Supuesto**: Se dispone de credenciales de Snowflake válidas para la fase 3.
*   **Supuesto**: El volumen de datos permite cargas batch diarias sin exceder ventanas de tiempo críticas.
*   **Riesgo**: Cambios en estructuras de páginas web pueden romper el scraping (Mitigación: Tests de contrato y alarmas en Airflow).
