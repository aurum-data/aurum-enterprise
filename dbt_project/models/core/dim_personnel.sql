-- Governance-by-design: PII columns are masked by default in local Gold;
-- Snowflake/Databricks profiles apply Dynamic Data Masking / Unity Catalog column masks.
select
    {{ surrogate_key(['personnel_id']) }} as personnel_sk,
    personnel_id,
    facility_id,
    substr(full_name, 1, 1) || '***' as masked_full_name,
    '***@meridian-industrial.example' as masked_email,
    '***-**-' || employee_ssn_last4 as masked_ssn,
    job_role,
    qualification_level,
    hire_date
from {{ ref('stg_personnel') }}
