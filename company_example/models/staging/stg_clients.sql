SELECT 
    CAST(incremental_number AS STRING) AS external_id,
    INITCAP(CAST(name AS STRING)) AS name,
    CAST(type AS STRING) AS type,
    REGEX_REPLACE(CAST(document AS STRING), '[\W]', '') AS document,
    CAST(phone_number AS STRING) AS phone_number,
    CAST(email AS STRING) AS email,
    INITCAP(CAST(address AS STRING)) AS address,
    CAST(zip_code AS STRING) AS zip_code,
    INITCAP(CAST(type_of_client AS STRING)) AS type_of_client,
    INITCAP(CAST(client_group AS STRING)) AS client_group,
    CAST(birthday AS DATE) AS birthday
FROM {{ ref('raw_clients') }}