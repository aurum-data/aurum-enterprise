select
    po.purchase_order_id,
    po.facility_id,
    po.supplier_id,
    po.part_id,
    cast(po.order_date as date) as order_date,
    cast(po.promised_delivery_date as date) as promised_delivery_date,
    cast(po.quantity_ordered as integer) as quantity_ordered,
    cast(po.unit_price_usd as double) as unit_price_usd,
    cast(po.total_order_value_usd as double) as total_order_value_usd,
    d.delivery_id,
    cast(d.actual_delivery_date as date) as actual_delivery_date,
    cast(d.quantity_delivered as integer) as quantity_delivered,
    cast(d.delay_days as integer) as delay_days,
    cast(d.is_on_time_in_full as boolean) as is_on_time_in_full
from {{ source('meridian_silver', 'purchase_orders') }} as po
left join {{ source('meridian_silver', 'supplier_deliveries') }} as d
    on po.purchase_order_id = d.purchase_order_id
