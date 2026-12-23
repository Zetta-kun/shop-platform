{{ config(materialized='view') }}

select
    customer_id,
    min(order_ts) as first_order_ts,
    max(order_ts) as last_order_ts,
    count(*) as total_orders,
    sum(case when status = 'paid' then total else 0 end) as lifetime_value
from {{ ref('stg_orders') }}
group by customer_id
