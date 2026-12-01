-- One row per ad. Campaign and ad set attributes are repeated on every row of the
-- legacy extract; splitting them into their own models is left for the marts work.
select
    cast(ad_id as varchar)                     as ad_id,
    cast(adset_id as varchar)                  as adset_id,
    cast(campaign_id as varchar)               as campaign_id,
    cast(campaign_name as varchar)             as campaign_name,
    cast(platform as varchar)                  as platform,
    cast(campaign_budget as decimal(18, 2))    as campaign_budget,
    cast(audience_segment as varchar)          as audience_segment,
    cast(creative_format as varchar)           as creative_format,
    cast(ad_headline as varchar)               as ad_headline,
    cast(legacy_product_codes as varchar)      as legacy_product_codes
from {{ source('company', 'legacy_marketing_extract') }}
