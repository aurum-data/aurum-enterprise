-- Custom singular test: Executive KPI summary percentages must remain within valid [0, 100] bounds
select
    facility_id,
    planned_maintenance_pct,
    supplier_otif_pct,
    avg_oee_pct
from {{ ref('mart_executive_kpi_summary') }}
where planned_maintenance_pct < 0 or planned_maintenance_pct > 100
   or supplier_otif_pct < 0 or supplier_otif_pct > 100
   or avg_oee_pct < 0 or avg_oee_pct > 100
