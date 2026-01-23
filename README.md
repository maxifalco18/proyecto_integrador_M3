# Proyecto Integrador M3 - Pipeline de Datos Airbnb NYC

Este proyecto implementa una solución completa de Ingeniería de Datos para la ingesta, procesamiento y análisis de datos de alojamientos de Airbnb en New York.

## 🎯 Objetivo del Negocio
El objetivo es centralizar y estandarizar la información dispersa de diversas fuentes (CSVs de Kaggle, datos de scraping y APIs de tipos de cambio) para permitir al equipo de analistas responder preguntas clave sobre:
*   Variación de precios por barrio y tipo de alojamiento.
*   Impacto de las reviews en la ocupación.
*   Tendencias de disponibilidad a lo largo del año.

## 🏗 Arquitectura de la Solución

El pipeline sigue un enfoque **ELT (Extract, Load, Transform)** priorizando la carga rápida al Data Warehouse y transformaciones posteriores.

### Componentes Principales
1.  **Orquestador (Apache Airflow)**: Gestiona el flujo de trabajo, reintentos y dependencias. Comienza inyectando datos y termina con la actualización de tablas.
2.  **Contenerización (Docker)**: Asegura que el entorno de ejecución (Airflow, librerías Python) sea reproducible en cualquier máquina.
3.  **Data Warehouse (Snowflake)**:
    *   **Esquema RAW**: Donde aterrizan los datos crudos (CSV y JSON tal cual llegan).
    *   **Esquema STAGING**: Vistas y tablas intermedias donde se limpian tipos de datos, se manejan nulos y se estandarizan formatos.

## 🚀 Guía de Instalación y Uso

### 1. Requisitos Previos
*   Docker Desktop instalado y corriendo.
*   Credenciales de Snowflake configuradas en el archivo `.env`.

### 2. Despliegue Automatizado
Para simplificar el inicio del entorno, se incluye el script `start_airflow.bat`.

**Pasos:**
1.  Abrir una terminal en la carpeta raíz del proyecto.
2.  Ejecutar:
    ```cmd
    start_airflow.bat
    ```
3.  El script verificará Docker, cargará las variables de entorno y levantará los servicios.
4.  Acceder a Airflow en: [http://localhost:8080](http://localhost:8080) (User/Pass: `airflow`).

### 3. Ejecución del Pipeline
Activar el DAG `m3_elt_pipeline`. Este se encargará de:
1.  Subir archivos locales a Snowflake Stages.
2.  Copiar datos a tablas RAW.
3.  Ejecutar procedimientos almacenados para poblar tablas finales.

## 📂 Organización del Código

*   `/airflow`: DAGs y configuración de despliegue.
*   `/sql`: Scripts DDL y DML organizados por capa (Staging, Schema).
*   `/src`: Módulos Python auxiliares para conexión y utilidades.
*   `/data`: Carpeta simulada de origen de datos.

---
**Nota**: Este proyecto fue desarrollado como parte del Módulo 3 de la especialización en Ingeniería de Datos.
