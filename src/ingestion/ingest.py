import argparse
import logging
import os
import requests
import pandas as pd
from datetime import datetime
from bs4 import BeautifulSoup
import time

# Configurar Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

RAW_PATH = os.getenv("RAW_PATH", "data/raw")

def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)

def save_to_raw(df, source_name, output_format='csv'):
    """Guarda el DataFrame en el directorio raw particionado por fecha."""
    today = datetime.now().strftime('%Y-%m-%d')
    output_dir = os.path.join(RAW_PATH, source_name, today)
    ensure_dir(output_dir)
    
    timestamp = datetime.now().strftime('%H%M%S')
    filename = f"{source_name}_{today}_{timestamp}.{output_format}"
    file_path = os.path.join(output_dir, filename)
    
    try:
        if output_format == 'csv':
            df.to_csv(file_path, index=False, encoding='utf-8')
        elif output_format == 'json':
            df.to_json(file_path, orient='records', lines=True)
        elif output_format == 'parquet':
            df.to_parquet(file_path, index=False)
        
        logger.info(f"Guardados exitosamente {len(df)} registros en {file_path}")
        return file_path
    except Exception as e:
        logger.error(f"Fallo al guardar datos: {e}")
        raise

def ingest_airbnb_csv(file_path_or_url):
    """Ingesta datos de Airbnb desde un CSV o URL."""
    logger.info(f"Ingestando datos de Airbnb desde {file_path_or_url}...")
    try:
        df = pd.read_csv(file_path_or_url)
        # Validación
        if df.empty:
            raise ValueError("El Dataframe está vacío")
        if 'id' not in df.columns:
             logger.warning("Columna esperada 'id' no encontrada en el CSV.")
             
        save_to_raw(df, "airbnb_csv", "csv")
    except Exception as e:
        logger.error(f"Error ingestando CSV de Airbnb: {e}")

def ingest_exchange_rates():
    """Ingesta tasas de cambio desde una API pública."""
    url = "https://api.exchangerate-api.com/v4/latest/USD"
    logger.info(f"Ingestando Tasas de Cambio desde {url}...")
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # Aplanar para estructura tabular
        rates = data.get('rates', {})
        df = pd.DataFrame(list(rates.items()), columns=['currency', 'rate'])
        df['base'] = data.get('base')
        df['date'] = data.get('date')
        df['timestamp'] = data.get('time_last_updated')
        
        save_to_raw(df, "exchange_rates", "json")
    except Exception as e:
        logger.error(f"Error ingestando Tasas de Cambio: {e}")

def ingest_neighborhoods_scraping():
    """Scrapea información de barrios desde Wikipedia (Ejemplo)."""
    url = "https://en.wikipedia.org/wiki/List_of_Manhattan_neighborhoods"
    logger.info(f"Scrapeando Barrios desde {url}...")
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        neighborhoods = []
        # Lógica específica de la estructura de la página
        
        tables = soup.find_all('table', {'class': 'wikitable'})
        if tables:
            df = pd.read_html(str(tables[0]))[0]
            # Limpieza básica
            df.columns = [c.lower().replace(' ', '_') for c in df.columns]
            save_to_raw(df, "neighborhoods_wiki", "csv")
        else:
            logger.warning("No se encontró ninguna wikitable en la página.")
            
    except Exception as e:
        logger.error(f"Error scrapeando barrios: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Script de Ingesta para Proyecto M3")
    parser.add_argument('--source', type=str, required=True, choices=['airbnb', 'rates', 'neighborhoods'], help="Fuente a ingestar")
    parser.add_argument('--path', type=str, help="Ruta del CSV (solo para airbnb)")
    
    args = parser.parse_args()
    
    if args.source == 'airbnb':
        if not args.path:
            logger.error("--path es requerido para la fuente airbnb")
        else:
            ingest_airbnb_csv(args.path)
    elif args.source == 'rates':
        ingest_exchange_rates()
    elif args.source == 'neighborhoods':
        ingest_neighborhoods_scraping()
