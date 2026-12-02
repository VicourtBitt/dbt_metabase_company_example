# dbt + Metabase company example

An example data pipeline for a fictional Brazilian financial services company:
clients, orders, products, price lists, CRM deals, leads and marketing ads.

## Target architecture

| Stage | Tool | Status |
|---|---|---|
| Extraction | dlt | Done: CSV extracts → DuckDB (local) or Parquet in RustFS |
| Storage | RustFS (S3-compatible, replaces MinIO) | Running: buckets `raw` and `curated` |
| Warehouse / query engine | Dremio | Running: reads raw Parquet from RustFS; dbt views in space `analytics` |
| Transformation | dbt | Staging and intermediate layers done; marts pending |
| Insertion (serving layer) | dlt → Postgres | Planned |
| Visualization | Metabase | Container running; no dashboards yet |
| Orchestration | Airflow standalone | Planned |

## Repository layout

```
data/source_system/  CSV extracts playing the role of the company's source system
extraction/          dlt pipeline that loads the extracts into the raw layer
docker-compose.yml   All services (storage, Dremio, Metabase)
.env.example         Settings for docker compose (copy to .env)
infra/storage/       Bucket creation script (run by the storage-init service)
infra/dremio/        Dremio bootstrap script (run by the dremio-init service)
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
  RustFS and the `analytics` space. It can be re-run safely.

| Service | URL | Login |
|---|---|---|
| RustFS console | http://localhost:9001 | `STORAGE_ACCESS_KEY` / `STORAGE_SECRET_KEY` |
| Dremio | http://localhost:9047 | `DREMIO_USER` / `DREMIO_PASSWORD` |
| Metabase | http://localhost:3000 | created on first visit |

### Running the pipeline against the stack

```bash
set -a && . ./.env && set +a
python extraction/pipeline.py --destination s3     # Parquet into s3://raw/company/
cd company_example && dbt build --target dremio
```

The dbt models then show up in Dremio under the `analytics` space.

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
