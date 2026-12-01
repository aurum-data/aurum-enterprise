select
    ef.failure_id,
    coalesce(a.asset_sk, 'UNKNOWN') as asset_sk,
    ef.asset_id,
    coalesce(f.facility_sk, 'UNKNOWN') as facility_sk,
    ef.facility_id,
    ef.failure_mode_id,
    ef.failure_timestamp,
    ef.failure_date,
    ef.severity,
    ef.downtime_hours,
    ef.estimated_lost_production_usd
from {{ ref('stg_failures') }} as ef
left join {{ ref('dim_asset') }} as a on ef.asset_id = a.asset_id
left join {{ ref('dim_facility') }} as f on ef.facility_id = f.facility_id
