select
    external_id                                as client_id,
    name                                       as client_name,
    type                                       as client_type,
    case type
        when 'F' then 'Individual'
        when 'J' then 'Company'
        when 'E' then 'Foreign'
    end                                        as client_type_label,
    type_of_client                             as industry,
    client_group,
    zip_code,
    birthday
from {{ ref('stg_clients') }}
