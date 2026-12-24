@echo off
echo Verificando si Docker esta corriendo...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker no esta corriendo. Por favor inicia Docker Desktop y espera a que arranque.
    pause
    exit /b
)

echo Iniciando Airflow...
cd airflow
docker compose --env-file ../.env down
docker compose --env-file ../.env up -d --build

echo.
echo Airflow se esta iniciando en segundo plano.
echo Espera unos minutos y accede a: http://localhost:8080
echo Usuario: airflow / Password: airflow
pause
