-- Shipping modes with invented penalty percentage from seed
select
    shipping_mode,
    penalty_pct
from {{ ref('shipping_penalty') }}