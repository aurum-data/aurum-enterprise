select
    production_id,
    facility_id,
    cast(production_date as date) as production_date,
    cast(target_units as integer) as target_units,
    cast(units_produced as integer) as units_produced,
    cast(scrap_units as integer) as scrap_units,
    cast(operating_hours as double) as operating_hours,
    cast(oee_pct as double) as oee_pct
from {{ source('meridian_silver', 'production_output') }}
