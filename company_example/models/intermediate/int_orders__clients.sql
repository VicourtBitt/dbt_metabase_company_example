-- Orders carry a client_type that often disagrees with the client's own type,
-- so they are joined on the incremental number alone, which always matches.
select
    orders.order_id,
    orders.client_external_id,
    clients.type                               as client_type,
    orders.client_type                         as order_client_type,
    orders.client_type <> clients.type         as has_client_type_mismatch,
    orders.ordered_at,
    orders.status,
    orders.payment_method,
    orders.attributed_ad_id
from {{ ref('stg_orders') }} as orders
inner join {{ ref('stg_clients') }} as clients
    on orders.client_external_id = clients.external_id
