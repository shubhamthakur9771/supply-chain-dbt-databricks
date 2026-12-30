-- One row per product
select
    product_id,
    max(product_name) as product_name,
    max(category_name) as category_name,
    max(department_name) as department_name
from {{ ref('stg_order_items') }}
group by product_id