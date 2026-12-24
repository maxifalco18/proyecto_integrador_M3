FROM apache/airflow:2.8.0-python3.10

COPY requirements.txt /requirements.txt

# Without the version and the constraints, pip upgrades Airflow itself to satisfy newer providers
RUN pip install --no-cache-dir "apache-airflow==2.8.0" -r /requirements.txt \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.8.0/constraints-3.10.txt"
