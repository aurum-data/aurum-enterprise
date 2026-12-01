select
    personnel_id,
    facility_id,
    full_name,
    email,
    employee_ssn_last4,
    job_role,
    cast(qualification_level as integer) as qualification_level,
    cast(hire_date as date) as hire_date
from {{ source('meridian_silver', 'personnel') }}
