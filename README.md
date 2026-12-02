# dbt + Metabase company example

An example data pipeline for a fictional Brazilian financial services company:
clients, orders, products, price lists, CRM deals, leads and marketing ads.

## Target architecture

| Stage | Tool | Status |
|---|---|---|
| Extraction | dlt | Done: CSV extracts → DuckDB (local) or Parquet in RustFS |
| Storage | RustFS (S3-compatible, replaces MinIO) | Running: buckets `raw` and `curated` |
| Warehouse / query engine | Dremio | Running: reads raw Parquet from RustFS; dbt views in space `analytics` |
| Transformation | dbt | Done: staging → intermediate → marts (Iceberg tables in `curated`) |
| Insertion (serving layer) | dlt → Postgres | Done: marts copied to the `warehouse` database over Arrow Flight |
| Visualization | Metabase | Done: setup job connects the warehouse and builds a starter dashboard |
| Orchestration | Airflow standalone + Cosmos | Done: `company_pipeline` DAG runs extract → dbt → publish |

## Repository layout

```
data/source_system/  CSV extracts playing the role of the company's source system
extraction/          dlt pipeline that loads the extracts into the raw layer
publishing/          dlt pipeline that copies the dbt marts into the serving Postgres
orchestration/       Airflow image (Dockerfile) and the company_pipeline DAG
docker-compose.yml   All services (storage, Dremio, Postgres, Metabase, Airflow)
.env.example         Settings for docker compose (copy to .env)
infra/storage/       Bucket creation script (run by the storage-init service)
infra/dremio/        Dremio bootstrap script (run by the dremio-init service)
infra/postgres/      Creates the warehouse database on Postgres's first start
infra/metabase/      Metabase setup script (run by the metabase-init service)
requirements.txt     Python dependencies (dlt, dbt)
company_example/     dbt project
```

## Running locally (DuckDB, no services needed)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python extraction/pipeline.py --destination duckdb
cd company_example && dbt build
```

The dlt pipeline loads the CSVs into the `company` schema of
`company_example/dev.duckdb`. `dbt build` then loads the seed, builds the models
and runs the tests. Two tests are
expected to warn: most `attributed_ad_id` values on orders and leads point to ads
that are missing from the marketing extract.

## Running the services

```bash
cp .env.example .env   # then change the passwords
docker compose up -d
```

Docker needs about 8 GB of memory for the whole stack (Dremio alone uses 4 GB).
On first start, two one-shot jobs prepare the stack and then exit:

- `storage-init` creates the `raw` and `curated` buckets.
- `dremio-init` creates the Dremio admin user, the `lake` S3 source pointing at
  RustFS and the `analytics` space.
- `metabase-init` creates the Metabase admin, connects the `warehouse` database
  (schema `marts` only) and builds the "Company overview" dashboard in the
  "Company example" collection. The dashboard fills in once the marts are published.

All three can be re-run safely, e.g. `docker compose run --rm metabase-init`.

The `warehouse` database is created by `infra/postgres/create_warehouse.sh`, which
Postgres only runs when its volume is new. If you started the stack before this
script existed, recreate the volume with `docker compose down -v`.

| Service | URL | Login |
|---|---|---|
| RustFS console | http://localhost:9001 | `STORAGE_ACCESS_KEY` / `STORAGE_SECRET_KEY` |
| Dremio | http://localhost:9047 | `DREMIO_USER` / `DREMIO_PASSWORD` |
| Metabase | http://localhost:3000 | `MB_ADMIN_EMAIL` / `MB_ADMIN_PASSWORD` |
| Warehouse (Postgres) | localhost:5432 | `WAREHOUSE_USER` / `WAREHOUSE_PASSWORD` |
| Airflow | http://localhost:8080 | no login (demo setting, see below) |

### Running the pipeline with Airflow

The `company_pipeline` DAG runs the whole flow daily (it starts paused):

1. `extract_raw`: dlt loads the CSVs into `s3://raw/company/` as Parquet.
2. `transform`: Cosmos turns each dbt model into a run task and a test task on Dremio.
3. `publish_marts`: dlt copies the marts into the `warehouse` database.

Unpause it and trigger a run from the Airflow UI, or:

```bash
docker exec airflow airflow dags unpause company_pipeline
docker exec airflow airflow dags trigger company_pipeline
```

The first `docker compose up` builds the Airflow image (Airflow 3.4 + Cosmos, with
dlt and dbt in a separate virtualenv so their dependencies never clash with
Airflow's). The repository is mounted read-only into the container, so DAG and
model changes apply without a rebuild; changes to `requirements.txt` need
`docker compose build airflow`.

**Demo-only settings:** Airflow runs in standalone mode with a SQLite metadata
database (lost when the container is recreated) and with every visitor treated
as an admin. Don't expose it beyond localhost.

### Running the pipeline by hand

```bash
set -a && . ./.env && set +a
python extraction/pipeline.py --destination s3       # Parquet into s3://raw/company/
(cd company_example && dbt build --target dremio)     # views in `analytics`, marts in lake.curated
python publishing/publish_marts.py --source dremio    # marts into the warehouse database
```

Then open the "Company overview" dashboard in Metabase.

To publish the local DuckDB marts instead (with the Postgres service running), use
`python publishing/publish_marts.py --source duckdb`.

### Why RustFS instead of MinIO

MinIO no longer publishes a community Docker image (the `minio/minio` Docker Hub
repository is gone and the Bitnami image was frozen in 2025). RustFS is an actively
maintained, Apache-2.0 drop-in with the same S3 API. Every other tool only sees a
generic S3 endpoint, so switching storage is a change to `docker-compose.yml`.
RustFS only supports path-style addressing, which the Dremio source is configured for.

## Known data quirks (handled in dbt)

- Orders and CRM deals carry a `client_type` that often disagrees with the client
  record, so they join to clients on the incremental number alone.
  `int_orders__clients.has_client_type_mismatch` flags those orders.
- Order lines and the marketing extract use legacy `prod_XXX` product codes. The
  `product_code_map` seed translates them, **assuming a positional mapping**
  (`prod_001` is the first product in `raw_products`).
- Price lists mix BRL and USD prices.
