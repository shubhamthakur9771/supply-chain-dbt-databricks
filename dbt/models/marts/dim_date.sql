-- Calendar table, one row per day, covering all order dates present in staging
with date_range as (
    select
        min(order_date) as start_date,
        max(order_date) as end_date
    from {{ ref('stg_order_items') }}
),

days as (
    select
        explode(
            sequence(start_date, end_date, interval 1 day)
        ) as date_day
    from date_range
),

calendar_parts as (
    select
        cast(date_day as date) as date,
        extract(year from date_day) as year,
        extract(month from date_day) as month_no,
        case extract(month from date_day)
            when 1 then 'Jan'
            when 2 then 'Feb'
            when 3 then 'Mar'
            when 4 then 'Apr'
            when 5 then 'May'
            when 6 then 'Jun'
            when 7 then 'Jul'
            when 8 then 'Aug'
            when 9 then 'Sep'
            when 10 then 'Oct'
            when 11 then 'Nov'
            else 'Dec'
        end as month_name
    from days
)

select
    date,
    year,
    month_no,
    concat(month_name, ' ', cast(year as varchar(4))) as year_month,
    year * 100 + month_no as year_month_no
from calendar_parts