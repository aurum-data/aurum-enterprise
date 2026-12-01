select
    fin.financial_txn_id,
    coalesce(f.facility_sk, 'UNKNOWN') as facility_sk,
    fin.facility_id,
    fin.transaction_date,
    fin.account_category,
    fin.reference_id,
    fin.amount_usd
from {{ ref('stg_financials') }} as fin
left join {{ ref('dim_facility') }} as f on fin.facility_id = f.facility_id
