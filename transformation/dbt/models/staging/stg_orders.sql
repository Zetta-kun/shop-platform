{{ config(materialized='view') }}

select
    order_id,
    customer_id,
    cast(total as double) as total,
    status,
    cast(ts as timestamp(6)) as order_ts
from {{ source('raw', 'orders') }}
where order_id is not null
