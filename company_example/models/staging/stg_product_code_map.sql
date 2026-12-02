select
    cast(legacy_product_code as varchar)       as legacy_product_code,
    cast(product_id as varchar)                as product_id
from {{ ref('product_code_map') }}
