# Ingestion

`ingest.py` extracts one source per run. Airflow calls it, and it can also run on its own:

```bash
docker build -t m3-ingestion .
docker run --rm -v "$(pwd)/../../data:/app/data" m3-ingestion --source rates
docker run --rm -v "$(pwd)/../../data:/app/data" m3-ingestion --source neighborhoods
docker run --rm -v "$(pwd)/../../data:/app/data" m3-ingestion --source airbnb --path data/AB_NYC_2019.csv
```

Files are written to `data/raw/<source>/<date>/`. Set `RAW_PATH` to change the folder.
