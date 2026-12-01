{{
    config(
        materialized='incremental',
        unique_key='reading_id',
        incremental_strategy='delete+insert'
    )
}}

select
    s.reading_id,
    coalesce(a.asset_sk, 'UNKNOWN') as asset_sk,
    s.asset_id,
    s.reading_timestamp,
    s.reading_date,
    s.temperature_c,
    s.vibration_mm_s,
    s.pressure_bar,
    s.rpm,
    s.anomaly_flag
from {{ ref('stg_sensors') }} as s
left join {{ ref('dim_asset') }} as a
    on s.asset_id = a.asset_id
{% if is_incremental() %}
where s.reading_timestamp > (select coalesce(max(reading_timestamp), cast('1900-01-01' as timestamp)) from {{ this }})
{% endif %}
