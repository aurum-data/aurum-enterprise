-- Downstream ML-ready feature dataset for Predictive Maintenance models
select
    r.asset_id,
    r.facility_id,
    r.asset_type_id,
    r.criticality,
    r.operating_hours_total,
    r.failure_count,
    r.sensor_reading_count,
    r.anomaly_count,
    round({{ safe_divide('r.anomaly_count', 'r.sensor_reading_count') }}, 4) as anomaly_rate,
    r.avg_temp_c,
    r.avg_vibration_mm_s,
    round(r.total_maintenance_cost_usd, 2) as total_maintenance_cost_usd,
    -- Transparent composite risk score (0-100) for downstream ML baseline / prioritization
    round(
        least(
            100.0,
            (r.failure_count * 18.0)
            + (100.0 * {{ safe_divide('r.anomaly_count', 'r.sensor_reading_count') }} * 0.6)
            + (case when r.criticality = 'CRITICAL' then 15.0 when r.criticality = 'HIGH' then 8.0 else 2.0 end)
        ),
        2
    ) as failure_risk_score
from {{ ref('int_asset_reliability_metrics') }} as r
