select
    reading_id,
    asset_id,
    cast(reading_timestamp as timestamp) as reading_timestamp,
    cast(substr(cast(reading_timestamp as varchar), 1, 10) as date) as reading_date,
    cast(temperature_c as double) as temperature_c,
    cast(vibration_mm_s as double) as vibration_mm_s,
    cast(pressure_bar as double) as pressure_bar,
    cast(rpm as double) as rpm,
    cast(anomaly_flag as boolean) as anomaly_flag
from {{ source('meridian_silver', 'sensor_readings') }}
