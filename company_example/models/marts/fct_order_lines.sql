-- One row per order line. Amounts are in the order's currency, assumed BRL
-- (the source has no currency on orders).
select
    lines.order_line_id,
    lines.order_id,
    orders.client_external_id                  as client_id,
    lines.product_id,
    lines.product_name,
    lines.category                             as product_category,
    orders.ordered_at,
    cast(orders.ordered_at as date)            as order_date,
    orders.status                              as order_status,
    orders.payment_method,
    orders.attributed_ad_id is not null        as is_ad_attributed,
    orders.has_client_type_mismatch,
    lines.quantity,
    lines.unit_sale_price,
    lines.total_amount
from {{ ref('int_order_lines__products') }} as lines
inner join {{ ref('int_orders__clients') }} as orders
    on lines.order_id = orders.order_id
