select
    cast(pricelist_id as varchar)              as pricelist_id,
    cast(product_id as varchar)                as product_id,
    cast(client_type as varchar)               as client_type,
    cast(final_price as decimal(18, 2))        as final_price,
    cast(currency as varchar)                  as currency
from {{ source('company', 'pricelists') }}
