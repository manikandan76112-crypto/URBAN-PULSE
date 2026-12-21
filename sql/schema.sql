-- Step 6.8 - Define the service requests table schema

CREATE TABLE IF NOT EXISTS service_requests (

    unique_key VARCHAR(32) PRIMARY KEY,
    created_date DATETIME(6) NOT NULL,
    closed_date DATETIME(6),
    due_date DATETIME(6),
    resolution_action_updated_date DATETIME(6),

    agency VARCHAR(64) NOT NULL,
    agency_name VARCHAR(255),
    complaint_type VARCHAR(255) NOT NULL,
    descriptor TEXT,
    descriptor_2 TEXT,
    status VARCHAR(64),
    resolution_description TEXT,

    borough VARCHAR(64),
    city VARCHAR(128),
    incident_zip VARCHAR(32),
    latitude DOUBLE,
    longitude DOUBLE,
    street_name VARCHAR(255),
    community_board VARCHAR(128),
    council_district VARCHAR(64),
    police_precinct VARCHAR(64),
    location_type VARCHAR(255),
    address_type VARCHAR(128),
    facility_type VARCHAR(255),
    open_data_channel_type VARCHAR(64),

    closure_before_creation BOOLEAN NOT NULL,
    deadline_before_creation BOOLEAN NOT NULL,
    update_before_creation BOOLEAN NOT NULL,
    date_quality_issue BOOLEAN NOT NULL,
    has_valid_coordinates BOOLEAN NOT NULL,
    is_closed BOOLEAN NOT NULL,
    closure_status_mismatch BOOLEAN NOT NULL,

    resolution_hours DOUBLE,
    created_year SMALLINT,
    created_month TINYINT,
    created_month_name VARCHAR(16),
    created_weekday VARCHAR(16),
    created_hour TINYINT,
    over_72_hours BOOLEAN,

    INDEX idx_created_date (created_date),
    INDEX idx_agency (agency),
    INDEX idx_borough (borough),
    INDEX idx_complaint_type (complaint_type),

    CHECK (resolution_hours >= 0),
    CHECK (created_month BETWEEN 1 AND 12),
    CHECK (created_hour BETWEEN 0 AND 23)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_0900_as_cs;