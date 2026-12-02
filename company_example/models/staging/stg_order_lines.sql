select
    cast(order_line_id as varchar)             as order_line_id,
    cast(order_id as varchar)                  as order_id,
    cast(product_id as varchar)                as legacy_product_code,
    cast(quantity as integer)                  as quantity,
    cast(unit_sale_price as decimal(18, 2))    as unit_sale_price,
    cast(total_amount as decimal(18, 2))       as total_amount
from {{ source('company', 'order_lines') }}
