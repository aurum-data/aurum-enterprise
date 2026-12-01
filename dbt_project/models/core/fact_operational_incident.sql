select
    inc.incident_id,
    coalesce(f.facility_sk, 'UNKNOWN') as facility_sk,
    inc.facility_id,
    coalesce(a.asset_sk, 'UNKNOWN') as asset_sk,
    inc.asset_id,
    coalesce(p.personnel_sk, 'UNKNOWN') as personnel_sk,
    inc.personnel_id,
    p.qualification_level,
    inc.incident_date,
    inc.incident_type,
    inc.severity_score,
    inc.lost_hours,
    inc.financial_impact_usd
from {{ ref('stg_incidents') }} as inc
left join {{ ref('dim_facility') }} as f on inc.facility_id = f.facility_id
left join {{ ref('dim_asset') }} as a on inc.asset_id = a.asset_id
left join {{ ref('dim_personnel') }} as p on inc.personnel_id = p.personnel_id
