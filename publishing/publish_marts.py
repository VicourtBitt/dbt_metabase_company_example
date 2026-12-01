"""Publishes the dbt marts to the serving Postgres database that Metabase reads.

Sources:
  dremio  full stack; reads the Iceberg marts through Dremio's Arrow Flight port
  duckdb  local development; reads the marts from the dbt project's DuckDB file

Usage:
  python publishing/publish_marts.py --source dremio
  python publishing/publish_marts.py --source duckdb
"""

import argparse
import os
from pathlib import Path

import dlt
import duckdb
import pyarrow.flight as flight
from dlt.destinations import postgres

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MARTS = ["dim_clients", "dim_products", "fct_order_lines", "fct_crm_deals"]
DATASET_NAME = os.environ.get("WAREHOUSE_SCHEMA", "marts")


def read_from_dremio(table_name):
    client = flight.FlightClient(os.environ.get("DREMIO_FLIGHT_URL", "grpc+tcp://localhost:32010"))
    token = client.authenticate_basic_token(os.environ["DREMIO_USER"], os.environ["DREMIO_PASSWORD"])
    options = flight.FlightCallOptions(headers=[token])
    source = os.environ.get("DREMIO_SOURCE_NAME", "lake")
    curated = os.environ.get("STORAGE_CURATED_BUCKET", "curated")
    query = f'SELECT * FROM "{source}"."{curated}"."{table_name}"'
    info = client.get_flight_info(flight.FlightDescriptor.for_command(query), options)
    return client.do_get(info.endpoints[0].ticket, options).read_all()


def read_from_duckdb(table_name):
    default_path = PROJECT_ROOT / "company_example" / "dev.duckdb"
    path = os.environ.get("DBT_DUCKDB_PATH", str(default_path))
    with duckdb.connect(path, read_only=True) as connection:
        return connection.sql(f"SELECT * FROM main.{table_name}").to_arrow_table()


READERS = {"dremio": read_from_dremio, "duckdb": read_from_duckdb}


def mart_rows(reader, table_name):
    yield reader(table_name)


def mart_resource(reader, table_name):
    return dlt.resource(
        mart_rows(reader, table_name), name=table_name, write_disposition="replace"
    )


def warehouse_destination():
    return postgres(
        credentials={
            "drivername": "postgresql",
            "host": os.environ.get("WAREHOUSE_HOST", "localhost"),
            "port": int(os.environ.get("WAREHOUSE_PORT", "5432")),
            "database": os.environ["WAREHOUSE_DB"],
            "username": os.environ["WAREHOUSE_USER"],
            "password": os.environ["WAREHOUSE_PASSWORD"],
        }
    )


def run(source_name):
    reader = READERS[source_name]
    pipeline = dlt.pipeline(
        pipeline_name=f"publish_marts_from_{source_name}",
        destination=warehouse_destination(),
        dataset_name=DATASET_NAME,
    )
    load_info = pipeline.run([mart_resource(reader, name) for name in MARTS])
    print(load_info)
    return load_info


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", choices=sorted(READERS), default="dremio")
    return parser.parse_args()


if __name__ == "__main__":
    run(parse_args().source)
