select
    cast(order_id as varchar)                  as order_id,
    cast(client_incremental_number as varchar) as client_external_id,
    cast(client_type as varchar)               as client_type,
    cast(order_date as timestamp)              as ordered_at,
    cast(status as varchar)                    as status,
    cast(payment_method as varchar)            as payment_method,
    {{ empty_to_null('attributed_ad_id') }}    as attributed_ad_id
from {{ source('company', 'orders') }}
