-- Current view of DIM_ASSET (SCD Type 2 history is maintained in snapshots/snap_dim_asset_scd2)
select
    {{ surrogate_key(['a.asset_id']) }} as asset_sk,
    a.asset_id,
    {{ surrogate_key(['a.facility_id']) }} as facility_sk,
    a.facility_id,
    {{ surrogate_key(['a.asset_type_id']) }} as asset_type_sk,
    a.asset_type_id,
    a.serial_number,
    a.install_date,
    a.criticality,
    a.status,
    a.operating_hours_total,
    a.updated_at,
    a.is_deleted
from {{ ref('stg_assets') }} as a
