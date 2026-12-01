{#- Turns blank text into NULL so not_null and relationships tests behave. -#}
{% macro empty_to_null(expression) %}
    nullif(trim(cast({{ expression }} as varchar)), '')
{% endmacro %}
