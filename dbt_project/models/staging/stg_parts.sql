select
    part_id,
    part_sku,
    part_name,
    category,
    primary_supplier_id,
    cast(unit_cost_usd as double) as unit_cost_usd,
    cast(reorder_point as integer) as reorder_point,
    cast(is_critical_spare as boolean) as is_critical_spare
from {{ source('meridian_silver', 'spare_parts') }}
