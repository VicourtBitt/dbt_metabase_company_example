"""Loads the source-system extracts into the raw layer.

Destinations:
  duckdb  local development; writes into the dbt project's DuckDB file
  s3      full stack; writes Parquet files into the RustFS "raw" bucket

Usage:
  python extraction/pipeline.py --destination duckdb
  python extraction/pipeline.py --destination s3
"""

import argparse
import os
from pathlib import Path

import dlt
from dlt.destinations import duckdb, filesystem

from source_system import company_source_system

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_NAME = os.environ.get("RAW_DATASET_NAME", "company")


def duckdb_destination():
    default_path = PROJECT_ROOT / "company_example" / "dev.duckdb"
    return duckdb(credentials=os.environ.get("DBT_DUCKDB_PATH", str(default_path)))


def s3_destination():
    return filesystem(
        bucket_url=f"s3://{os.environ.get('STORAGE_RAW_BUCKET', 'raw')}",
        credentials={
            "aws_access_key_id": os.environ["STORAGE_ACCESS_KEY"],
            "aws_secret_access_key": os.environ["STORAGE_SECRET_KEY"],
            "endpoint_url": os.environ.get("STORAGE_ENDPOINT_URL", "http://localhost:9000"),
            "region_name": "us-east-1",
        },
        layout="{table_name}/{load_id}.{file_id}.{ext}",
    )


DESTINATIONS = {"duckdb": duckdb_destination, "s3": s3_destination}


def run(destination_name):
    pipeline = dlt.pipeline(
        pipeline_name=f"company_raw_{destination_name}",
        destination=DESTINATIONS[destination_name](),
        dataset_name=DATASET_NAME,
    )
    load_format = "parquet" if destination_name == "s3" else None
    load_info = pipeline.run(company_source_system(), loader_file_format=load_format)
    print(load_info)
    return load_info


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--destination", choices=sorted(DESTINATIONS), default="duckdb")
    return parser.parse_args()


if __name__ == "__main__":
    run(parse_args().destination)
