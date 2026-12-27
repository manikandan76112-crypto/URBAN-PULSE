-- ============================================================
-- Step 9.2.15 - Safe publication of validated staging data
--
-- Business Question:
-- How can newly validated data replace published data
-- without losing the previous dataset?
--
-- Prerequisites:
-- 1. Staging load completed successfully.
-- 2. Staging validation completed successfully.
-- 3. No concurrent loading or publication process.
-- 4. Publication explicitly approved in MySQL session.
-- ============================================================

USE urban_pulse_db;


-- Step 1 - Generate a unique backup table name

SET @backup_table = CONCAT(
    'service_requests_backup_',
    DATE_FORMAT(UTC_TIMESTAMP(), '%Y%m%d_%H%i%s'),
    '_',
    LEFT(REPLACE(UUID(), '-', ''), 8)
);


-- Step 2 - Capture and reset publication approval

SET @publication_approved = COALESCE(
    @urbanpulse_publish, 0
);

SET @urbanpulse_publish = 0;


-- Step 3 - Verify staging table row count

SET @staging_count = NULL;

SELECT COUNT(*)
INTO @staging_count
FROM service_requests_staging;


-- Step 4 - Prepare safe publication statement

SET @publish_query = IF(

    @publication_approved = 1
    AND @staging_count = 100000,

    CONCAT(
        'RENAME TABLE ',
        'service_requests TO `',
        @backup_table,
        '`, ',
        'service_requests_staging TO service_requests'
    ),

    'SELECT ''Publication blocked: approval or row count check failed.'' AS publication_status'

);


-- Step 5 - Display the planned operation

SELECT
    @backup_table AS planned_backup_table,
    @staging_count AS staging_records,
    @publish_query AS planned_operation;


-- Step 6 - Execute approved publication

PREPARE publication_statement
FROM @publish_query;

EXECUTE publication_statement;

DEALLOCATE PREPARE publication_statement;