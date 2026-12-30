{{
    config(
        materialized='incremental',
        unique_key='order_item_id',
        incremental_strategy='merge'
    )
}}

select
    order_item_id,
    order_id,
    order_date,
    shipping_date,
    customer_id,
    product_id,
    geography_key,
    shipping_mode,
    order_status,
    delivery_status,
    payment_type,
    late_delivery_flag,
    days_actual,
    days_scheduled,
    days_actual - days_scheduled as delay_days,
    quantity,
    gross_sales,
    discount,
    net_sales,
    profit
from {{ ref('stg_order_items') }}
{% if is_incremental() %}
where order_date >= (select date_add(max(order_date), -30) from {{ this }})
{% endif %}