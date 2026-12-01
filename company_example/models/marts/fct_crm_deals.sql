-- One row per CRM deal, with the lead's acquisition source.
select
    deals.deal_id,
    deals.lead_id,
    deals.sales_rep_id,
    deals.client_external_id                   as client_id,
    deals.pipeline_stage,
    deals.pipeline_stage in ('Closed Won', 'Closed Lost') as is_closed,
    deals.pipeline_stage = 'Closed Won'        as is_won,
    leads.lead_source,
    deals.estimated_value,
    deals.created_date,
    deals.closed_date
from {{ ref('stg_crm_deals') }} as deals
left join {{ ref('stg_leads') }} as leads
    on deals.lead_id = leads.lead_id
