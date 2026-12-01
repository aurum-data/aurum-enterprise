-- Custom singular test: Silver quarantine must prevent any negative downtime from reaching Gold
select
    work_order_id,
    downtime_hours
from {{ ref('fact_maintenance') }}
where downtime_hours < 0
