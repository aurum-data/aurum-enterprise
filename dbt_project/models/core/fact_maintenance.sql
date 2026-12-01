select
    m.work_order_id,
    coalesce(a.asset_sk, 'UNKNOWN') as asset_sk,
    m.asset_id,
    coalesce(f.facility_sk, 'UNKNOWN') as facility_sk,
    m.facility_id,
    coalesce(p.personnel_sk, 'UNKNOWN') as personnel_sk,
    m.failure_id,
    m.work_order_type,
    case when m.work_order_type = 'PLANNED' then 1 else 0 end as is_planned_flag,
    m.opened_timestamp,
    m.opened_date,
    m.labor_hours,
    m.parts_cost_usd,
    m.total_cost_usd,
    m.downtime_hours,
    m.parts_shortage_delay_hours,
    m.status
from {{ ref('stg_maintenance') }} as m
left join {{ ref('dim_asset') }} as a on m.asset_id = a.asset_id
left join {{ ref('dim_facility') }} as f on m.facility_id = f.facility_id
left join {{ ref('dim_personnel') }} as p on m.assigned_personnel_id = p.personnel_id
