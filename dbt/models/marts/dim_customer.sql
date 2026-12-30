-- Latest details per customer
with ranked_customers as (
    select
        customer_id,
        customer_segment,
        customer_city,
        customer_state,
        customer_country,
        row_number() over (
            partition by customer_id
            order by order_ts desc, order_item_id desc
        ) as row_num
    from {{ ref('stg_order_items') }}
)

select
    customer_id,
    customer_segment,
    customer_city,
    customer_state,
    customer_country
from ranked_customers
where row_num = 1