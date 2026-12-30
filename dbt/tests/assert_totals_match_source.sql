-- Fails if fact lost or duplicated rows/money compared with raw table
with raw_totals as (
    select
        count(*) as row_count,
        sum(cast(net_sales as decimal(14, 2))) as net_sales_total
    from {{ source('raw', 'order_items') }}
),

fact_totals as (
    select
        count(*) as row_count,
        sum(net_sales) as net_sales_total
    from {{ ref('fact_order_items') }}
)

select 1 as failure
from raw_totals
cross join fact_totals
where raw_totals.row_count <> fact_totals.row_count
   or abs(raw_totals.net_sales_total - fact_totals.net_sales_total) > 1