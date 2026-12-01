select
    pr.purchase_order_id,
    pr.delivery_id,
    coalesce(f.facility_sk, 'UNKNOWN') as facility_sk,
    pr.facility_id,
    coalesce(s.supplier_sk, 'UNKNOWN') as supplier_sk,
    pr.supplier_id,
    coalesce(pt.part_sk, 'UNKNOWN') as part_sk,
    pr.part_id,
    pr.order_date,
    pr.promised_delivery_date,
    pr.actual_delivery_date,
    pr.quantity_ordered,
    pr.quantity_delivered,
    pr.unit_price_usd,
    pr.total_order_value_usd,
    pr.delay_days,
    pr.is_on_time_in_full
from {{ ref('stg_procurement') }} as pr
left join {{ ref('dim_facility') }} as f on pr.facility_id = f.facility_id
left join {{ ref('dim_supplier') }} as s on pr.supplier_id = s.supplier_id
left join {{ ref('dim_part') }} as pt on pr.part_id = pt.part_id
