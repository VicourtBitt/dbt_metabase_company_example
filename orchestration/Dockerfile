# Airflow standalone with Cosmos, plus a separate virtualenv for the pipeline
# tools (dlt, dbt) so their dependencies never clash with Airflow's.
FROM apache/airflow:3.4.0-python3.12

ARG AIRFLOW_VERSION=3.4.0
ARG PYTHON_VERSION=3.12
ARG COSMOS_VERSION=1.16.0

RUN pip install --no-cache-dir \
        "apache-airflow==${AIRFLOW_VERSION}" \
        "astronomer-cosmos==${COSMOS_VERSION}" \
        --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"

COPY requirements.txt /tmp/pipeline-requirements.txt
RUN python -m venv /home/airflow/venvs/pipeline \
    && /home/airflow/venvs/pipeline/bin/pip install --no-cache-dir -r /tmp/pipeline-requirements.txt
