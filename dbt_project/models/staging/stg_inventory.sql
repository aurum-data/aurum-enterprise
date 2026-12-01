select
    inventory_txn_id,
    facility_id,
    part_id,
    cast(transaction_date as date) as transaction_date,
    transaction_type,
    cast(quantity_change as integer) as quantity_change,
    cast(unit_cost_usd as double) as unit_cost_usd,
    cast(is_stockout_event as boolean) as is_stockout_event
from {{ source('meridian_silver', 'inventory_transactions') }}
