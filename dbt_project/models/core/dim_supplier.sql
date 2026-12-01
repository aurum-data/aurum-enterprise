select
    {{ surrogate_key(['supplier_id']) }} as supplier_sk,
    supplier_id,
    supplier_name,
    region,
    supplier_tier,
    contracted_lead_time_days,
    quality_rating
from {{ ref('stg_suppliers') }}
