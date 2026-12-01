select
    facility_id,
    facility_name,
    region,
    country,
    timezone,
    capacity_tier,
    cast(downtime_cost_per_hour_usd as double) as downtime_cost_per_hour_usd,
    cast(operational_risk_factor as double) as operational_risk_factor
from {{ source('meridian_silver', 'facilities') }}
