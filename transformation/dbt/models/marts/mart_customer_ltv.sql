{{ config(materialized='table') }}

select
    customer_id,
    lifetime_value,
    total_orders,
    first_order_ts,
    last_order_ts,
    case
        when lifetime_value >= 500 then 'high'
        when lifetime_value >= 100 then 'medium'
        else 'low'
    end as segment
from {{ ref('stg_customers') }}
