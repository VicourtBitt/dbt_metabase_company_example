-- Order lines use legacy prod_XXX codes; product_code_map translates them to product IDs.
select
    order_lines.order_line_id,
    order_lines.order_id,
    order_lines.legacy_product_code,
    products.product_id,
    products.product_name,
    products.category,
    order_lines.quantity,
    order_lines.unit_sale_price,
    order_lines.total_amount
from {{ ref('stg_order_lines') }} as order_lines
inner join {{ ref('stg_product_code_map') }} as code_map
    on order_lines.legacy_product_code = code_map.legacy_product_code
inner join {{ ref('stg_products') }} as products
    on code_map.product_id = products.product_id
