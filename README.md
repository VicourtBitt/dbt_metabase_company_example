# dbt + Metabase company example

An example data pipeline for a fictional Brazilian financial services company:
clients, orders, products, price lists, CRM deals, leads and marketing ads.

## Target architecture

| Stage | Tool | Status |
|---|---|---|
| Extraction | dlt | Planned (data currently comes from dbt seeds) |
| Storage | MinIO | Planned |
| Warehouse / query engine | Dremio | Planned (dbt runs on DuckDB for now) |
| Transformation | dbt | Staging and intermediate layers done; marts pending |
| Insertion (serving layer) | dlt → Postgres | Planned |
| Visualization | Metabase | Container running; no dashboards yet |
| Orchestration | Airflow standalone | Planned |

## Repository layout

```
docker-compose.yml   Metabase and its Postgres application database
.env.example         Settings for docker compose (copy to .env)
requirements.txt     Python dependencies (dbt)
company_example/     dbt project
```

## Running dbt locally (DuckDB)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd company_example
dbt build
```

`dbt build` loads the seeds, builds the models and runs the tests. Two tests are
expected to warn: most `attributed_ad_id` values on orders and leads point to ads
that are missing from the marketing extract.

## Running Metabase

```bash
cp .env.example .env   # then change MB_DB_PASS
docker compose up -d
```

Metabase is served at http://localhost:3000.

## Known data quirks (handled in dbt)

- Orders and CRM deals carry a `client_type` that often disagrees with the client
  record, so they join to clients on the incremental number alone.
  `int_orders__clients.has_client_type_mismatch` flags those orders.
- Order lines and the marketing extract use legacy `prod_XXX` product codes. The
  `product_code_map` seed translates them, **assuming a positional mapping**
  (`prod_001` is the first product in `raw_products`).
- Price lists mix BRL and USD prices.
