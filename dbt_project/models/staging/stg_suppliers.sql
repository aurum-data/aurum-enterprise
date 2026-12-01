select
    supplier_id,
    supplier_name,
    region,
    supplier_tier,
    cast(contracted_lead_time_days as integer) as contracted_lead_time_days,
    cast(quality_rating as double) as quality_rating
from {{ source('meridian_silver', 'suppliers') }}
