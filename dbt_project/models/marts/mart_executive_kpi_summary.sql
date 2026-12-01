with fac_assets as (
    select
        facility_id,
        count(*) as active_asset_count
    from {{ ref('dim_asset') }}
    where not is_deleted
    group by facility_id
),
fac_failures as (
    select
        facility_id,
        count(*) as failure_count,
        round(sum(downtime_hours), 2) as total_downtime_hours,
        round(sum(estimated_lost_production_usd), 2) as total_lost_production_usd
    from {{ ref('fact_equipment_failure') }}
    group by facility_id
),
fac_maint as (
    select
        facility_id,
        count(*) as work_order_count,
        round(sum(total_cost_usd), 2) as total_maintenance_cost_usd,
        round(100.0 * {{ safe_divide('sum(is_planned_flag)', 'count(*)') }}, 2) as planned_maintenance_pct
    from {{ ref('fact_maintenance') }}
    group by facility_id
),
fac_proc as (
    select
        facility_id,
        round(100.0 * {{ safe_divide('sum(case when is_on_time_in_full then 1 else 0 end)', 'count(*)') }}, 2) as supplier_otif_pct
    from {{ ref('fact_procurement') }}
    group by facility_id
),
fac_inc as (
    select
        facility_id,
        count(*) as incident_count
    from {{ ref('fact_operational_incident') }}
    group by facility_id
),
fac_prod as (
    select
        facility_id,
        sum(units_produced) as total_units_produced,
        round(avg(oee_pct), 2) as avg_oee_pct
    from {{ ref('fact_production') }}
    group by facility_id
)
select
    f.facility_id,
    f.facility_name,
    f.region,
    f.country,
    f.capacity_tier,
    coalesce(a.active_asset_count, 0) as active_asset_count,
    coalesce(fl.failure_count, 0) as failure_count,
    coalesce(fl.total_downtime_hours, 0.0) as total_downtime_hours,
    coalesce(fl.total_lost_production_usd, 0.0) as total_lost_production_usd,
    coalesce(m.work_order_count, 0) as work_order_count,
    coalesce(m.total_maintenance_cost_usd, 0.0) as total_maintenance_cost_usd,
    coalesce(m.planned_maintenance_pct, 0.0) as planned_maintenance_pct,
    coalesce(pr.supplier_otif_pct, 0.0) as supplier_otif_pct,
    coalesce(inc.incident_count, 0) as incident_count,
    coalesce(pd.total_units_produced, 0) as total_units_produced,
    coalesce(pd.avg_oee_pct, 0.0) as avg_oee_pct
from {{ ref('dim_facility') }} as f
left join fac_assets as a on f.facility_id = a.facility_id
left join fac_failures as fl on f.facility_id = fl.facility_id
left join fac_maint as m on f.facility_id = m.facility_id
left join fac_proc as pr on f.facility_id = pr.facility_id
left join fac_inc as inc on f.facility_id = inc.facility_id
left join fac_prod as pd on f.facility_id = pd.facility_id
