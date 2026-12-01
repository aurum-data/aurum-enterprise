select
    inv.inventory_txn_id,
    coalesce(f.facility_sk, 'UNKNOWN') as facility_sk,
    inv.facility_id,
    coalesce(pt.part_sk, 'UNKNOWN') as part_sk,
    inv.part_id,
    inv.transaction_date,
    inv.transaction_type,
    inv.quantity_change,
    inv.unit_cost_usd,
    round(inv.quantity_change * inv.unit_cost_usd, 2) as transaction_value_usd,
    inv.is_stockout_event
from {{ ref('stg_inventory') }} as inv
left join {{ ref('dim_facility') }} as f on inv.facility_id = f.facility_id
left join {{ ref('dim_part') }} as pt on inv.part_id = pt.part_id
