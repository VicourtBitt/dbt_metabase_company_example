select
    cast(product_id as varchar)                as product_id,
    cast(product_name as varchar)              as product_name,
    cast(category as varchar)                  as category,
    cast(base_price as decimal(18, 2))         as base_price
from {{ source('company', 'products') }}
