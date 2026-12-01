select
    asset_type_id,
    asset_type_name,
    category,
    cast(expected_mtbf_hours as double) as expected_mtbf_hours,
    default_criticality,
    cast(nominal_temp_c as double) as nominal_temp_c,
    cast(nominal_vibration_mm_s as double) as nominal_vibration_mm_s
from {{ source('meridian_silver', 'equipment_types') }}
