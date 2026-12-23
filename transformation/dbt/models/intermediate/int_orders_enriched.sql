{{ config(materialized='view') }}

select
    o.order_id,
    o.customer_id,
    o.total,
    o.status,
    o.order_ts,
    c.first_order_ts,
    c.last_order_ts,
    c.total_orders,
    c.lifetime_value
from {{ ref('stg_orders') }} o
left join {{ ref('stg_customers') }} c
    on o.customer_id = c.customer_id
