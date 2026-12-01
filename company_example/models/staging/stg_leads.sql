with source as (
    select
        *,
        {{ digits_only('cast(phone as varchar)') }} as phone_digits
    from {{ source('company', 'leads') }}
)

select
    cast(lead_id as varchar)                   as lead_id,
    cast(full_name as varchar)                 as full_name,
    {{ empty_to_null('company_name') }}        as company_name,
    lower(cast(email as varchar))              as email,
    -- Numbers come with and without the +55 country code; store them all with it.
    case
        when length(phone_digits) in (10, 11) then '55' || phone_digits
        else phone_digits
    end                                        as phone_number,
    cast(lead_source as varchar)               as lead_source,
    {{ empty_to_null('attributed_ad_id') }}    as attributed_ad_id,
    cast(created_at as timestamp)              as created_at
from source
