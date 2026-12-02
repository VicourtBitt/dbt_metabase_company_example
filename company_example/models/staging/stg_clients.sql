select
    cast(incremental_number as varchar)        as external_id,
    {{ initcap('cast(name as varchar)') }}     as name,
    cast(type as varchar)                      as type,
    {{ digits_only('cast(document as varchar)') }} as document,
    cast(phone_number as varchar)              as phone_number,
    lower(cast(email as varchar))              as email,
    {{ initcap('cast(address as varchar)') }}  as address,
    cast(zip_code as varchar)                  as zip_code,
    {{ initcap('cast(type_of_client as varchar)') }} as type_of_client,
    {{ initcap('cast(client_group as varchar)') }}   as client_group,
    cast(birthday as date)                     as birthday
from {{ source('company', 'clients') }}
