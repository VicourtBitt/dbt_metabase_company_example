# company_example dbt project

## Layers

- Sources (`models/staging/_sources.yml`): raw extracts loaded by dlt as text.
  The location depends on the target: `company` schema on DuckDB,
  `lake.raw.company` on Dremio.
- `seeds/product_code_map.csv`: hand-made mapping from legacy `prod_XXX` codes
  to product IDs.
- `models/staging/`: one model per source, with typed and cleaned columns.
- `models/intermediate/`: fixes for the broken keys between sources.
- `models/marts/`: tables for reporting (`dim_clients`, `dim_products`,
  `fct_order_lines`, `fct_crm_deals`). On Dremio they are Iceberg tables in
  `lake.curated`; `publishing/publish_marts.py` copies them to Postgres.

## Targets

Configured in `profiles.yml` and picked with `DBT_TARGET` or `--target`:

- `dev` (default): local DuckDB file `dev.duckdb`.
- `dremio`: the full stack. Needs `docker compose up` and the dlt pipeline run
  with `--destination s3`. Reads `DREMIO_USER` and `DREMIO_PASSWORD` from the
  environment.

Run dbt from this folder: the DuckDB path in `profiles.yml` is relative to it.

## Cross-database macros

The models must run on both DuckDB and Dremio, so engine-specific SQL goes
through dispatched macros in `macros/`: `initcap` (DuckDB has no `INITCAP`) and
`digits_only` (DuckDB's `regexp_replace` needs the `g` flag) and
`iso_to_timestamp` (Dremio rejects the ISO `T` separator and keeps only milliseconds).
