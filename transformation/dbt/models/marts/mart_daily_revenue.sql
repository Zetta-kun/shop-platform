{{ config(materialized='table') }}

select
    cast(date_trunc('day', order_ts) as date) as revenue_date,
    sum(total) as revenue,
    count(*) as order_count,
    count(distinct customer_id) as unique_customers
from {{ ref('int_orders_enriched') }}
where status = 'paid'
group by 1
