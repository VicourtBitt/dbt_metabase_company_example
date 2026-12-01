"""End-to-end pipeline: extract (dlt) -> transform (dbt on Dremio) -> publish (dlt).

1. extract_raw     loads the source-system CSVs into the RustFS raw bucket as Parquet
2. transform       runs every dbt model and its tests on Dremio, one task per model (Cosmos)
3. publish_marts   copies the marts from Dremio into the serving Postgres for Metabase
"""

import os
from datetime import datetime
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from cosmos import DbtTaskGroup, ExecutionConfig, ProfileConfig, ProjectConfig

PROJECT_DIR = Path(os.environ.get("PIPELINE_PROJECT_DIR", "/opt/airflow/project"))
VENV_BIN = Path(os.environ.get("PIPELINE_VENV", "/home/airflow/venvs/pipeline")) / "bin"
DBT_PROJECT_DIR = PROJECT_DIR / "company_example"

PROFILE_CONFIG = ProfileConfig(
    profile_name="company_example",
    target_name="dremio",
    profiles_yml_filepath=DBT_PROJECT_DIR / "profiles.yml",
)

with DAG(
    dag_id="company_pipeline",
    description="Extract with dlt, transform with dbt on Dremio, publish marts for Metabase",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["dlt", "dbt", "dremio", "metabase"],
    doc_md=__doc__,
):
    extract_raw = BashOperator(
        task_id="extract_raw",
        bash_command=f"{VENV_BIN}/python {PROJECT_DIR}/extraction/pipeline.py --destination s3",
    )

    transform = DbtTaskGroup(
        group_id="transform",
        project_config=ProjectConfig(DBT_PROJECT_DIR),
        profile_config=PROFILE_CONFIG,
        execution_config=ExecutionConfig(dbt_executable_path=str(VENV_BIN / "dbt")),
        operator_args={"install_deps": False},
    )

    publish_marts = BashOperator(
        task_id="publish_marts",
        bash_command=f"{VENV_BIN}/python {PROJECT_DIR}/publishing/publish_marts.py --source dremio",
    )

    extract_raw >> transform >> publish_marts
