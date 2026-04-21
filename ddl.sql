-- =============================================================================
-- WorkSafe Queensland Demo — Snowflake Object Setup
-- Workers' Compensation Claims & Fraud Event Streaming
-- =============================================================================
-- Run as ACCOUNTADMIN
-- =============================================================================

USE ROLE ACCOUNTADMIN;

-- ─── Database & Schema ───────────────────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS WORKSAFE_QLD_DEMO;
CREATE SCHEMA IF NOT EXISTS WORKSAFE_QLD_DEMO.RAW;

-- ─── Warehouse ───────────────────────────────────────────────────────────────

CREATE WAREHOUSE IF NOT EXISTS WORKSAFE_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE;

-- ─── RAW.INCOMING_CLAIMS ────────────────────────────────────────────────────
-- Workers' compensation claims lodged via WorkCover Queensland

CREATE OR REPLACE TABLE WORKSAFE_QLD_DEMO.RAW.INCOMING_CLAIMS (
    CLAIM_ID                VARCHAR(40)     NOT NULL,
    CLAIM_NUMBER            VARCHAR(20)     NOT NULL,
    WORKER_ID               VARCHAR(40)     NOT NULL,
    WORKER_FIRST_NAME       VARCHAR(100),
    WORKER_LAST_NAME        VARCHAR(100),
    WORKER_DOB              DATE,
    WORKER_GENDER           VARCHAR(10),
    WORKER_PHONE            VARCHAR(40),
    WORKER_EMAIL            VARCHAR(200),
    WORKER_POSTCODE         VARCHAR(10),
    WORKER_SUBURB           VARCHAR(100),
    WORKER_STATE            VARCHAR(10)     DEFAULT 'QLD',
    EMPLOYER_ID             VARCHAR(40),
    EMPLOYER_NAME           VARCHAR(200),
    EMPLOYER_ABN            VARCHAR(20),
    EMPLOYER_INDUSTRY       VARCHAR(100),
    EMPLOYER_POSTCODE       VARCHAR(10),
    POLICY_NUMBER           VARCHAR(40),
    INJURY_DATE             TIMESTAMP_NTZ,
    LODGEMENT_DATE          TIMESTAMP_NTZ,
    NOTIFICATION_DATE       TIMESTAMP_NTZ,
    INJURY_TYPE             VARCHAR(100),
    INJURY_SUBTYPE          VARCHAR(200),
    BODY_LOCATION           VARCHAR(100),
    BODY_SIDE               VARCHAR(20),
    MECHANISM_OF_INJURY     VARCHAR(200),
    AGENCY_OF_INJURY        VARCHAR(200),
    SEVERITY                VARCHAR(30),
    CLAIM_TYPE              VARCHAR(60),
    CLAIM_STATUS            VARCHAR(40),
    WEEKLY_COMP_AMOUNT      NUMBER(12,2),
    MEDICAL_COSTS           NUMBER(12,2),
    REHAB_COSTS             NUMBER(12,2),
    TOTAL_INCURRED          NUMBER(14,2),
    TIME_LOST_DAYS          NUMBER(6),
    WORK_CAPACITY           VARCHAR(40),
    RETURN_TO_WORK_DATE     DATE,
    TREATING_PROVIDER       VARCHAR(200),
    TREATING_PROVIDER_TYPE  VARCHAR(60),
    HOSPITAL_NAME           VARCHAR(200),
    CLAIM_ASSESSOR_ID       VARCHAR(40),
    CLAIM_ASSESSOR_NAME     VARCHAR(200),
    LODGEMENT_CHANNEL       VARCHAR(30),
    RISK_SCORE              NUMBER(5,2),
    IS_FLAGGED              BOOLEAN         DEFAULT FALSE,
    FLAG_REASON             VARCHAR(200),
    EVENT_TIMESTAMP         TIMESTAMP_NTZ   NOT NULL,
    RECORD_SOURCE           VARCHAR(30)     DEFAULT 'STREAMING'
);

-- ─── RAW.FRAUD_EVENTS ───────────────────────────────────────────────────────
-- Fraud detection events raised by analytics/rules engine on claims

CREATE OR REPLACE TABLE WORKSAFE_QLD_DEMO.RAW.FRAUD_EVENTS (
    FRAUD_EVENT_ID          VARCHAR(40)     NOT NULL,
    CLAIM_ID                VARCHAR(40)     NOT NULL,
    CLAIM_NUMBER            VARCHAR(20),
    WORKER_ID               VARCHAR(40),
    WORKER_NAME             VARCHAR(200),
    EMPLOYER_ID             VARCHAR(40),
    EMPLOYER_NAME           VARCHAR(200),
    PROVIDER_ID             VARCHAR(40),
    PROVIDER_NAME           VARCHAR(200),
    PROVIDER_TYPE           VARCHAR(60),
    FRAUD_TYPE              VARCHAR(60),
    FRAUD_SUBTYPE           VARCHAR(200),
    SEVERITY                VARCHAR(20),
    CONFIDENCE_SCORE        NUMBER(5,4),
    RULE_ID                 VARCHAR(40),
    RULE_NAME               VARCHAR(200),
    RULE_CATEGORY           VARCHAR(60),
    TRIGGER_DETAILS         VARCHAR(2000),
    RELATED_CLAIMS          VARCHAR(500),
    ANOMALY_INDICATORS      VARCHAR(1000),
    FINANCIAL_IMPACT        NUMBER(14,2),
    INVESTIGATION_STATUS    VARCHAR(40),
    INVESTIGATOR_ID         VARCHAR(40),
    INVESTIGATOR_NAME       VARCHAR(200),
    ALERT_TIMESTAMP         TIMESTAMP_NTZ,
    INVESTIGATION_START     TIMESTAMP_NTZ,
    RESOLUTION_TIMESTAMP    TIMESTAMP_NTZ,
    RESOLUTION_OUTCOME      VARCHAR(60),
    RECOVERED_AMOUNT        NUMBER(14,2),
    PENALTY_AMOUNT          NUMBER(14,2),
    REFERRED_TO_POLICE      BOOLEAN         DEFAULT FALSE,
    DESCRIPTION             VARCHAR(2000),
    EVENT_TIMESTAMP         TIMESTAMP_NTZ   NOT NULL,
    RECORD_SOURCE           VARCHAR(30)     DEFAULT 'STREAMING'
);

-- ─── Pipes (Snowpipe Streaming V2) ──────────────────────────────────────────

CREATE OR REPLACE PIPE WORKSAFE_QLD_DEMO.RAW.INCOMING_CLAIMS_PIPE AS
    COPY INTO WORKSAFE_QLD_DEMO.RAW.INCOMING_CLAIMS FROM @~;

CREATE OR REPLACE PIPE WORKSAFE_QLD_DEMO.RAW.FRAUD_EVENTS_PIPE AS
    COPY INTO WORKSAFE_QLD_DEMO.RAW.FRAUD_EVENTS FROM @~;

-- ─── Role & Grants ──────────────────────────────────────────────────────────

CREATE ROLE IF NOT EXISTS WORKSAFE_STREAMING_ROLE;

GRANT USAGE ON DATABASE WORKSAFE_QLD_DEMO TO ROLE WORKSAFE_STREAMING_ROLE;
GRANT USAGE ON SCHEMA WORKSAFE_QLD_DEMO.RAW TO ROLE WORKSAFE_STREAMING_ROLE;
GRANT INSERT, SELECT ON ALL TABLES IN SCHEMA WORKSAFE_QLD_DEMO.RAW TO ROLE WORKSAFE_STREAMING_ROLE;
GRANT OPERATE ON ALL PIPES IN SCHEMA WORKSAFE_QLD_DEMO.RAW TO ROLE WORKSAFE_STREAMING_ROLE;
GRANT USAGE ON WAREHOUSE WORKSAFE_WH TO ROLE WORKSAFE_STREAMING_ROLE;

-- ─── Service User (key-pair auth) ───────────────────────────────────────────
-- Step 1: Generate RSA key pair
--   openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -nocrypt -out worksafe_streamer_rsa_key.p8
--   openssl rsa -in worksafe_streamer_rsa_key.p8 -pubout -out worksafe_streamer_rsa_key.pub
--
-- Step 2: Create user with the public key:
-- CREATE USER IF NOT EXISTS WORKSAFE_STREAMING_SVC
--     TYPE = SERVICE
--     DEFAULT_ROLE = WORKSAFE_STREAMING_ROLE
--     DEFAULT_WAREHOUSE = WORKSAFE_WH
--     RSA_PUBLIC_KEY = '<paste contents of worksafe_streamer_rsa_key.pub here>';
-- GRANT ROLE WORKSAFE_STREAMING_ROLE TO USER WORKSAFE_STREAMING_SVC;

-- =============================================================================
