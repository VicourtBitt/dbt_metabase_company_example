{#- Casts ISO-8601 text like 2025-07-07T20:43:25.484952 to a timestamp.
    Dremio rejects the 'T' separator and keeps only milliseconds. -#}
{% macro iso_to_timestamp(expression) %}
    {{ return(adapter.dispatch('iso_to_timestamp', 'company_example')(expression)) }}
{% endmacro %}

{% macro default__iso_to_timestamp(expression) %}
    cast(left(replace(cast({{ expression }} as varchar), 'T', ' '), 23) as timestamp)
{% endmacro %}

{% macro duckdb__iso_to_timestamp(expression) %}
    cast({{ expression }} as timestamp)
{% endmacro %}
