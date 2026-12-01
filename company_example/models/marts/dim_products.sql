select
    product_id,
    product_name,
    category,
    base_price
from {{ ref('stg_products') }}
