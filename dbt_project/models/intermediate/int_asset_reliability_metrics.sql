select
    a.asset_id,
    a.facility_id,
    a.asset_type_id,
    a.criticality,
    a.status,
    a.operating_hours_total,
    coalesce(f.failure_count, 0) as failure_count,
    coalesce(f.total_failure_downtime_hours, 0.0) as total_failure_downtime_hours,
    coalesce(f.total_lost_production_usd, 0.0) as total_lost_production_usd,
    coalesce(m.work_order_count, 0) as work_order_count,
    coalesce(m.total_maintenance_cost_usd, 0.0) as total_maintenance_cost_usd,
    coalesce(m.total_shortage_delay_hours, 0.0) as total_shortage_delay_hours,
    coalesce(s.sensor_reading_count, 0) as sensor_reading_count,
    coalesce(s.anomaly_count, 0) as anomaly_count,
    coalesce(s.avg_temp_c, 0.0) as avg_temp_c,
    coalesce(s.avg_vibration_mm_s, 0.0) as avg_vibration_mm_s
from {{ ref('dim_asset') }} as a
left join (
    select
        asset_id,
        count(*) as failure_count,
        sum(downtime_hours) as total_failure_downtime_hours,
        sum(estimated_lost_production_usd) as total_lost_production_usd
    from {{ ref('fact_equipment_failure') }}
    group by asset_id
) as f on a.asset_id = f.asset_id
left join (
    select
        asset_id,
        count(*) as work_order_count,
        sum(total_cost_usd) as total_maintenance_cost_usd,
        sum(parts_shortage_delay_hours) as total_shortage_delay_hours
    from {{ ref('fact_maintenance') }}
    group by asset_id
) as m on a.asset_id = m.asset_id
left join (
    select
        asset_id,
        count(*) as sensor_reading_count,
        sum(case when anomaly_flag then 1 else 0 end) as anomaly_count,
        round(avg(temperature_c), 2) as avg_temp_c,
        round(avg(vibration_mm_s), 3) as avg_vibration_mm_s
    from {{ ref('fact_sensor_reading') }}
    group by asset_id
) as s on a.asset_id = s.asset_id
