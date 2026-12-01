select
    failure_id,
    asset_id,
    facility_id,
    failure_mode_id,
    cast(failure_timestamp as timestamp) as failure_timestamp,
    cast(substr(cast(failure_timestamp as varchar), 1, 10) as date) as failure_date,
    severity,
    cast(downtime_hours as double) as downtime_hours,
    cast(estimated_lost_production_usd as double) as estimated_lost_production_usd
from {{ source('meridian_silver', 'equipment_failures') }}
