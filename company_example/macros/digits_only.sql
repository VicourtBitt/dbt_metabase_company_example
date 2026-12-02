{#- Removes every non-digit character. DuckDB needs the 'g' flag to replace all matches. -#}
{% macro digits_only(expression) %}
    {{ return(adapter.dispatch('digits_only', 'company_example')(expression)) }}
{% endmacro %}

{% macro default__digits_only(expression) %}
    regexp_replace({{ expression }}, '[^0-9]', '')
{% endmacro %}

{% macro duckdb__digits_only(expression) %}
    regexp_replace({{ expression }}, '[^0-9]', '', 'g')
{% endmacro %}
