# Ingestion Module

Este módulo maneja la extracción de datos desde diversas fuentes usando Python y Docker.

## Estructura
- `ingest.py`: Script principal.
- `Dockerfile`: Definición del entorno.
- `requirements.txt`: Dependencias.

## Cómo correr con Docker

1. **Construir la imagen**:
   ```bash
   docker build -t m3-ingestion:v1 .
   ```

2. **Ejecutar Ingesta de Tasas de Cambio**:
   ```bash
   docker run --rm -v "C:/Users/CTI23994/Dropbox/Data Engineering - HENRY/M3/proyecto_integrador_M3/data/raw:/app/data/raw" m3-ingestion:v1 --source rates
   ```

3. **Ejecutar Ingesta de Scraping**:
   ```bash
   docker run --rm -v "C:/Users/CTI23994/Dropbox/Data Engineering - HENRY/M3/proyecto_integrador_M3/data/raw:/app/data/raw" m3-ingestion:v1 --source neighborhoods
   ```

4. **Ejecutar Ingesta de Airbnb CSV**:
   Debes montar el archivo CSV dentro del contenedor.
   ```bash
   docker run --rm -v "C:/Users/CTI23994/Dropbox/Data Engineering - HENRY/M3/proyecto_integrador_M3/data/raw:/app/data/raw" -v "PATH_AL_CSV:/data/input.csv" m3-ingestion:v1 --source airbnb --path /data/input.csv
   ```
