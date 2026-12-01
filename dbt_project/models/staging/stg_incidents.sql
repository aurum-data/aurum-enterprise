select
    incident_id,
    facility_id,
    asset_id,
    personnel_id,
    cast(incident_date as date) as incident_date,
    incident_type,
    cast(severity_score as integer) as severity_score,
    cast(lost_hours as double) as lost_hours,
    cast(financial_impact_usd as double) as financial_impact_usd
from {{ source('meridian_silver', 'operational_incidents') }}
