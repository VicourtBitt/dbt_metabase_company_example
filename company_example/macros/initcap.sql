{#- Title-cases a text expression. Dremio and Postgres have INITCAP natively; DuckDB does not. -#}
{% macro initcap(expression) %}
    {{ return(adapter.dispatch('initcap', 'company_example')(expression)) }}
{% endmacro %}

{% macro default__initcap(expression) %}
    initcap({{ expression }})
{% endmacro %}

{% macro duckdb__initcap(expression) %}
    array_to_string(
        list_transform(
            string_split(lower({{ expression }}), ' '),
            lambda word: upper(word[1]) || word[2:]
        ),
        ' '
    )
{% endmacro %}
