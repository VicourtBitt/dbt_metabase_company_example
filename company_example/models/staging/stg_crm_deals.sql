select
    cast(deal_id as varchar)                   as deal_id,
    cast(lead_id as varchar)                   as lead_id,
    cast(sales_rep_id as varchar)              as sales_rep_id,
    cast(pipeline_stage as varchar)            as pipeline_stage,
    cast(estimated_value as decimal(18, 2))    as estimated_value,
    cast(created_date as date)                 as created_date,
    cast({{ empty_to_null('closed_date') }} as date) as closed_date,
    {{ empty_to_null('client_type') }}         as client_type,
    {{ empty_to_null('client_incremental_number') }} as client_external_id
from {{ source('company', 'crm_deals') }}
