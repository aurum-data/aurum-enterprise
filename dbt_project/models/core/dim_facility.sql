select
    {{ surrogate_key(['facility_id']) }} as facility_sk,
    facility_id,
    facility_name,
    region,
    country,
    timezone,
    capacity_tier,
    downtime_cost_per_hour_usd,
    operational_risk_factor
from {{ ref('stg_facilities') }}
