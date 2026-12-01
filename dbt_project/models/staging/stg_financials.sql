select
    financial_txn_id,
    facility_id,
    cast(transaction_date as date) as transaction_date,
    account_category,
    reference_id,
    cast(amount_usd as double) as amount_usd
from {{ source('meridian_silver', 'financial_transactions') }}
