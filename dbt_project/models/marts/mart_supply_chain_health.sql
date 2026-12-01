select
    s.supplier_id,
    s.supplier_name,
    s.region,
    s.supplier_tier,
    s.contracted_lead_time_days,
    s.quality_rating,
    count(p.purchase_order_id) as total_orders,
    round(sum(p.total_order_value_usd), 2) as total_spend_usd,
    round(avg(p.delay_days), 2) as avg_delay_days,
    round(100.0 * {{ safe_divide('sum(case when p.is_on_time_in_full then 1 else 0 end)', 'count(p.purchase_order_id)') }}, 2) as otif_pct
from {{ ref('dim_supplier') }} as s
left join {{ ref('fact_procurement') }} as p
    on s.supplier_id = p.supplier_id
group by
    s.supplier_id,
    s.supplier_name,
    s.region,
    s.supplier_tier,
    s.contracted_lead_time_days,
    s.quality_rating
