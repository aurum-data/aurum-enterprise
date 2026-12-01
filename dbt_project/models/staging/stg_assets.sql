select
    asset_id,
    facility_id,
    asset_type_id,
    serial_number,
    cast(install_date as date) as install_date,
    criticality,
    status,
    cast(operating_hours_total as bigint) as operating_hours_total,
    cast(updated_at as timestamp) as updated_at,
    coalesce(cast(_is_deleted as boolean), false) as is_deleted
from {{ source('meridian_silver', 'assets') }}
