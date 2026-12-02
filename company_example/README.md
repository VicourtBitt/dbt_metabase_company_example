# company_example dbt project

## Layers

- `seeds/`: raw CSV extracts (`raw_*`) plus `product_code_map`, a hand-made
  mapping from legacy `prod_XXX` codes to product IDs.
- `models/staging/`: one model per source, with typed and cleaned columns.
- `models/intermediate/`: fixes for the broken keys between sources.

## Targets

Configured in `profiles.yml` and picked with `DBT_TARGET` or `--target`:

- `dev` (default): local DuckDB file `dev.duckdb`.
- `dremio`: for the full pipeline. Needs the Dremio and MinIO services and
  `dbt-dremio`, which are not set up yet.

## Cross-database macros

The models must run on both DuckDB and Dremio, so engine-specific SQL goes
through dispatched macros in `macros/`: `initcap` (DuckDB has no `INITCAP`) and
`digits_only` (DuckDB's `regexp_replace` needs the `g` flag).
