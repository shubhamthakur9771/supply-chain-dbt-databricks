-- One row per market / region / country combination
select distinct
    geography_key,
    market,
    order_region,
    order_country
from {{ ref('stg_order_items') }}