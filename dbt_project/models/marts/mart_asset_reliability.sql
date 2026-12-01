select
    r.asset_id,
    r.facility_id,
    f.facility_name,
    f.region,
    atp.asset_type_name,
    r.criticality,
    r.status,
    r.operating_hours_total,
    r.failure_count,
    round(r.total_failure_downtime_hours, 2) as total_downtime_hours,
    round(r.total_lost_production_usd, 2) as total_lost_production_usd,
    r.work_order_count,
    round(r.total_maintenance_cost_usd, 2) as total_maintenance_cost_usd,
    round(r.total_shortage_delay_hours, 2) as total_shortage_delay_hours,
    r.anomaly_count,
    r.avg_temp_c,
    r.avg_vibration_mm_s
from {{ ref('int_asset_reliability_metrics') }} as r
left join {{ ref('dim_facility') }} as f on r.facility_id = f.facility_id
left join {{ ref('dim_asset_type') }} as atp on r.asset_type_id = atp.asset_type_id
