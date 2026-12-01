{% snapshot snap_dim_asset_scd2 %}

{{
    config(
      unique_key='asset_id',
      strategy='check',
      check_cols=['facility_id', 'criticality', 'status', 'is_deleted'],
      invalidate_hard_deletes=True
    )
}}

select
    asset_id,
    facility_id,
    asset_type_id,
    serial_number,
    install_date,
    criticality,
    status,
    operating_hours_total,
    updated_at,
    is_deleted
from {{ ref('stg_assets') }}

{% endsnapshot %}
