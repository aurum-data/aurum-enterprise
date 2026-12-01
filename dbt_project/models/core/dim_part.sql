select
    {{ surrogate_key(['part_id']) }} as part_sk,
    part_id,
    part_sku,
    part_name,
    category,
    primary_supplier_id,
    unit_cost_usd,
    reorder_point,
    is_critical_spare
from {{ ref('stg_parts') }}
