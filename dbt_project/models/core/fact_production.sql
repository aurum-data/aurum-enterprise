select
    prod.production_id,
    coalesce(f.facility_sk, 'UNKNOWN') as facility_sk,
    prod.facility_id,
    prod.production_date,
    prod.target_units,
    prod.units_produced,
    prod.scrap_units,
    prod.operating_hours,
    prod.oee_pct
from {{ ref('stg_production') }} as prod
left join {{ ref('dim_facility') }} as f on prod.facility_id = f.facility_id
