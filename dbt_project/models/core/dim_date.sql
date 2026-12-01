with date_spine as (
    select distinct production_date as date_day from {{ ref('stg_production') }}
    union
    select distinct failure_date as date_day from {{ ref('stg_failures') }}
    union
    select distinct opened_date as date_day from {{ ref('stg_maintenance') }}
    union
    select distinct order_date as date_day from {{ ref('stg_procurement') }}
)
select
    cast(
        extract(year from date_day) * 10000
        + extract(month from date_day) * 100
        + extract(day from date_day)
        as integer
    ) as date_key,
    date_day,
    extract(year from date_day) as calendar_year,
    extract(quarter from date_day) as calendar_quarter,
    extract(month from date_day) as calendar_month,
    extract(day from date_day) as day_of_month,
    case
        when extract(month from date_day) in (12, 1, 2) then 'WINTER'
        when extract(month from date_day) in (3, 4, 5) then 'SPRING'
        when extract(month from date_day) in (6, 7, 8) then 'SUMMER'
        else 'AUTUMN'
    end as season
from date_spine
where date_day is not null
