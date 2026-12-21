-- Step 6.12 - Publish the validated staging table

RENAME TABLE
    service_requests TO service_requests_previous,
    service_requests_staging TO service_requests;