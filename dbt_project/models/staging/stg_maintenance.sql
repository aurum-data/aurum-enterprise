select
    work_order_id,
    asset_id,
    facility_id,
    failure_id,
    assigned_personnel_id,
    work_order_type,
    cast(opened_timestamp as timestamp) as opened_timestamp,
    cast(substr(cast(opened_timestamp as varchar), 1, 10) as date) as opened_date,
    cast(labor_hours as double) as labor_hours,
    cast(parts_cost_usd as double) as parts_cost_usd,
    cast(total_cost_usd as double) as total_cost_usd,
    cast(downtime_hours as double) as downtime_hours,
    cast(parts_shortage_delay_hours as double) as parts_shortage_delay_hours,
    status
from {{ source('meridian_silver', 'maintenance_work_orders') }}
