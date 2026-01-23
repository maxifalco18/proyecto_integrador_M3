# Criterios de Aceptación y QA

Este documento define los criterios de aprobación para cada avance del proyecto.

## Avance 1: Arquitectura (Completado)
- [x] Documento `architecture.md` cubre flujo ELT, tecnologías y mapeo de preguntas.
- [x] Diagrama `architecture.mmd` muestra orquestador, fuentes y DWH claramente.
- [x] Definición de capas (`data_layers.md`) clara y alineada con estándar Medallion (Raw/Silver/Gold).

## Avance 2: Ingesta (Ingestion Engineer)
- [ ] **Reproducibilidad**: Ejecutar `docker run <imagen> --source airbnb` descarga y guarda datos sin errores.
- [ ] **Persistencia**: Los archivos aparecen en `data/raw/<fuente>/<YYYY-MM-DD>/`.
- [ ] **Idempotencia**: Ejecutar el script 2 veces el mismo día no duplica datos incorrectamente (o sobreescribe, o versiona, según definición).
- [ ] **Validación**: Logs reportan cantidad de registros extraídos y tamaño de archivo.

## Avance 3: Transformación (Analytics Engineer)
- [ ] **Data Quality**:
    *   No hay duplicados en PKs de tablas `dim_`.
    *   Fechas en formato válido.
    *   Precios numéricos positivos.
- [ ] **Business Logic**:
    *   Tablas Gold responden queries de las consignas (ej. Avg Price por Barrio).
    *   Cálculos coinciden con verificaciones manuales en CSV (spot check).
- [ ] **Integración**: Datos de API (moneda) cruzan correctamente con datos de CSV.

## Avance 4: Orquestación y CI/CD (DevOps)
- [ ] **Airflow**:
    *   DAG visualizable en UI.
    *   Tareas en verde (Success) tras corrida completa.
    *   Reintentos configurados (retries > 0).
- [ ] **GitHub Actions**:
    *   Pipeline CI (Lint + Test) pasa en verde en cada Push a `DEV`.
    *   Bloqueo de Merge si los tests fallan.
