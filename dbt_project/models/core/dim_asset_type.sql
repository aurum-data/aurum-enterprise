select
    {{ surrogate_key(['asset_type_id']) }} as asset_type_sk,
    asset_type_id,
    asset_type_name,
    category,
    expected_mtbf_hours,
    default_criticality,
    nominal_temp_c,
    nominal_vibration_mm_s
from {{ ref('stg_equipment_types') }}
