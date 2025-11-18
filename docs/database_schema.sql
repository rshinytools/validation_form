-- CSR Validation Form Generator - Database Schema
-- PostgreSQL 15+
-- Note: Database and user are created by Docker environment variables
-- This script only creates tables, views, and functions

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================
-- CORE TABLES
-- ============================================

-- 1. Uploads table - Track all Excel uploads
CREATE TABLE uploads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255) NOT NULL,
    file_hash VARCHAR(64),  -- For duplicate detection
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- User entered configuration
    protocol_no VARCHAR(50),
    project_name VARCHAR(100),
    final_output_path TEXT,
    final_program_path TEXT,
    validation_output_path TEXT,
    validation_program_path TEXT,

    -- Statistics
    total_rows INTEGER DEFAULT 0,
    pass_count INTEGER DEFAULT 0,
    fail_count INTEGER DEFAULT 0,
    pending_count INTEGER DEFAULT 0,
    sheets_processed TEXT[], -- Array of sheet names

    -- Metadata
    processing_time_ms INTEGER,
    ip_address INET
);

-- Index for statistics queries
CREATE INDEX idx_uploads_date ON uploads(upload_date);
CREATE INDEX idx_uploads_protocol ON uploads(protocol_no);

-- ============================================

-- 2. Generated forms table - Track each generated DOCX
CREATE TABLE generated_forms (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    upload_id UUID REFERENCES uploads(id) ON DELETE CASCADE,

    -- Form details
    sheet_name VARCHAR(100) NOT NULL,  -- Task name (SDTM, ADaM, TFLs)
    validator_name VARCHAR(100) NOT NULL,
    filename VARCHAR(255) NOT NULL,
    file_path TEXT,  -- Storage location

    -- Statistics
    row_count INTEGER NOT NULL,
    generation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    file_size_bytes BIGINT,

    -- Download tracking
    download_count INTEGER DEFAULT 0,
    last_downloaded TIMESTAMP
);

-- Index for quick lookups
CREATE INDEX idx_forms_upload ON generated_forms(upload_id);
CREATE INDEX idx_forms_validator ON generated_forms(validator_name);
CREATE INDEX idx_forms_date ON generated_forms(generation_date);

-- ============================================

-- 3. Mapping templates - Save successful mappings for reuse
CREATE TABLE mapping_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_name VARCHAR(100) UNIQUE NOT NULL,

    -- Mapping configuration (JSON)
    mappings JSONB NOT NULL,
    /* Example structure:
    {
        "Programs": "program_name",
        "Output": "output_name",
        "Validation programmer": "validator_name",
        "Validation Status": "validation_status"
    }
    */

    -- Usage tracking
    usage_count INTEGER DEFAULT 0,
    last_used TIMESTAMP,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Optional metadata
    description TEXT,
    sheet_type VARCHAR(50)  -- SDTM, ADaM, TFLs, or ALL
);

-- ============================================

-- 4. Daily statistics - For dashboard
CREATE TABLE daily_statistics (
    date DATE PRIMARY KEY,

    -- Upload metrics
    upload_count INTEGER DEFAULT 0,
    unique_protocols INTEGER DEFAULT 0,

    -- Form generation metrics
    forms_generated INTEGER DEFAULT 0,
    unique_validators INTEGER DEFAULT 0,

    -- Status distribution
    total_pass_items INTEGER DEFAULT 0,
    total_fail_items INTEGER DEFAULT 0,
    total_pending_items INTEGER DEFAULT 0,

    -- Performance metrics
    avg_processing_time_ms INTEGER,
    max_processing_time_ms INTEGER,

    -- File metrics
    total_rows_processed INTEGER DEFAULT 0,
    avg_rows_per_form DECIMAL(10, 2)
);

-- ============================================
-- OPTIONAL TABLES (For Enhanced Features)
-- ============================================

-- 5. Validation items - Store individual rows (optional for detailed tracking)
CREATE TABLE validation_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    form_id UUID REFERENCES generated_forms(id) ON DELETE CASCADE,

    -- Item details
    row_number INTEGER,
    program_name VARCHAR(255),
    output_name VARCHAR(255),
    validation_program_name VARCHAR(255),
    validation_output_name VARCHAR(255),
    validator_name VARCHAR(100),
    validation_status VARCHAR(20),
    validation_date DATE,
    comments TEXT,
    deviation_id VARCHAR(50)
);

-- Only create this index if you need to query individual items
CREATE INDEX idx_items_form ON validation_items(form_id);

-- ============================================
-- VIEWS FOR EASY REPORTING
-- ============================================

-- View: Recent activity
CREATE VIEW recent_activity AS
SELECT
    u.upload_date,
    u.filename,
    u.protocol_no,
    u.project_name,
    COUNT(DISTINCT f.id) as forms_generated,
    u.pass_count,
    u.fail_count,
    u.pending_count
FROM uploads u
LEFT JOIN generated_forms f ON f.upload_id = u.id
WHERE u.upload_date > CURRENT_TIMESTAMP - INTERVAL '7 days'
GROUP BY u.id
ORDER BY u.upload_date DESC;

-- View: Validator workload
CREATE VIEW validator_workload AS
SELECT
    validator_name,
    COUNT(*) as total_forms,
    SUM(row_count) as total_rows,
    MAX(generation_date) as last_activity,
    COUNT(DISTINCT upload_id) as unique_projects
FROM generated_forms
WHERE generation_date > CURRENT_TIMESTAMP - INTERVAL '30 days'
GROUP BY validator_name
ORDER BY total_forms DESC;

-- View: Protocol summary
CREATE VIEW protocol_summary AS
SELECT
    protocol_no,
    project_name,
    COUNT(DISTINCT id) as upload_count,
    SUM(pass_count) as total_pass,
    SUM(fail_count) as total_fail,
    SUM(pending_count) as total_pending,
    MAX(upload_date) as last_updated
FROM uploads
WHERE protocol_no IS NOT NULL
GROUP BY protocol_no, project_name
ORDER BY last_updated DESC;

-- ============================================
-- FUNCTIONS FOR STATISTICS
-- ============================================

-- Function: Update daily statistics
CREATE OR REPLACE FUNCTION update_daily_statistics()
RETURNS void AS $$
BEGIN
    INSERT INTO daily_statistics (
        date,
        upload_count,
        forms_generated,
        unique_validators,
        total_pass_items,
        total_fail_items,
        total_pending_items,
        avg_processing_time_ms
    )
    SELECT
        CURRENT_DATE,
        COUNT(DISTINCT u.id),
        COUNT(DISTINCT f.id),
        COUNT(DISTINCT f.validator_name),
        SUM(u.pass_count),
        SUM(u.fail_count),
        SUM(u.pending_count),
        AVG(u.processing_time_ms)::INTEGER
    FROM uploads u
    LEFT JOIN generated_forms f ON f.upload_id = u.id
    WHERE DATE(u.upload_date) = CURRENT_DATE
    ON CONFLICT (date) DO UPDATE SET
        upload_count = EXCLUDED.upload_count,
        forms_generated = EXCLUDED.forms_generated,
        unique_validators = EXCLUDED.unique_validators,
        total_pass_items = EXCLUDED.total_pass_items,
        total_fail_items = EXCLUDED.total_fail_items,
        total_pending_items = EXCLUDED.total_pending_items,
        avg_processing_time_ms = EXCLUDED.avg_processing_time_ms;
END;
$$ LANGUAGE plpgsql;

-- ============================================
-- SAMPLE QUERIES (For Reference - Not Executed)
-- ============================================

-- NOTE: The queries below are examples only. Uncomment to use them manually.

/*
-- Get upload history with form counts
SELECT
    u.upload_date,
    u.filename,
    u.protocol_no,
    u.project_name,
    u.pass_count || ' Pass / ' || u.fail_count || ' Fail / ' || u.pending_count || ' Pending' as status_summary,
    COUNT(f.id) as forms_generated
FROM uploads u
LEFT JOIN generated_forms f ON f.upload_id = u.id
GROUP BY u.id
ORDER BY u.upload_date DESC
LIMIT 20;

-- Get forms for a specific upload
SELECT
    sheet_name as task,
    validator_name,
    row_count,
    filename,
    generation_date
FROM generated_forms
WHERE upload_id = 'YOUR-UUID-HERE'
ORDER BY sheet_name, validator_name;

-- Get weekly statistics
SELECT
    DATE_TRUNC('week', date) as week,
    SUM(upload_count) as uploads,
    SUM(forms_generated) as forms,
    SUM(unique_validators) as validators,
    ROUND(AVG(avg_processing_time_ms)) as avg_time_ms
FROM daily_statistics
WHERE date > CURRENT_DATE - INTERVAL '4 weeks'
GROUP BY DATE_TRUNC('week', date)
ORDER BY week DESC;

-- Find most used mapping templates
SELECT
    template_name,
    usage_count,
    last_used,
    sheet_type,
    description
FROM mapping_templates
ORDER BY usage_count DESC
LIMIT 10;
*/
