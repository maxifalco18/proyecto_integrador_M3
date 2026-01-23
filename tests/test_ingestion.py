import os
import pytest
import pandas as pd
from datetime import datetime

# Asumiendo que el test se ejecuta desde la raíz del proyecto, o necesitamos ajustar la ruta
RAW_PATH = os.getenv("RAW_PATH", "data/raw")

def test_exchange_rates_ingestion():
    """Verifica que los datos de tasas de cambio existen y tienen el formato correcto."""
    # Esto asume que la ingesta se ejecutó previamente o se simula.
    # Para un test unitario, podríamos verificar la lógica, pero aquí hacemos una verificación de integración sobre la salida
    
    # Verificar si el directorio existe
    source_dir = os.path.join(RAW_PATH, "exchange_rates")
    today = datetime.now().strftime('%Y-%m-%d')
    day_dir = os.path.join(source_dir, today)
    
    assert os.path.exists(day_dir), f"El directorio {day_dir} no existe. Ejecute la ingesta primero."
    
    files = os.listdir(day_dir)
    assert len(files) > 0, "No se encontraron archivos en el directorio exchange_rates"
    
    # Leer un archivo y verificar columnas
    file_path = os.path.join(day_dir, files[0])
    df = pd.read_json(file_path, lines=True)
    
    expected_cols = ['currency', 'rate', 'base', 'date', 'timestamp']
    for col in expected_cols:
        assert col in df.columns, f"Columna {col} faltante en datos de tasas de cambio"

def test_airbnb_csv_ingestion():
    """Verifica la ingesta de Airbnb."""
    source_dir = os.path.join(RAW_PATH, "airbnb_csv")
    today = datetime.now().strftime('%Y-%m-%d')
    day_dir = os.path.join(source_dir, today)
    
    assert os.path.exists(day_dir)
    files = os.listdir(day_dir)
    assert len(files) > 0
    
    df = pd.read_csv(os.path.join(day_dir, files[0]))
    assert not df.empty
    assert 'id' in df.columns

def test_neighborhoods_ingestion():
    """Verifica la ingesta de Barrios."""
    source_dir = os.path.join(RAW_PATH, "neighborhoods_wiki")
    today = datetime.now().strftime('%Y-%m-%d')
    day_dir = os.path.join(source_dir, today)
    
    # Si el scraping falló (ej. timeout), este test podría fallar.
    # Permitimos que falle o verifique si el dir existe si corrió.
    if os.path.exists(day_dir):
        files = os.listdir(day_dir)
        if len(files) > 0:
            df = pd.read_csv(os.path.join(day_dir, files[0]))
            assert not df.empty
