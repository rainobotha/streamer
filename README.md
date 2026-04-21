# WorkSafe QLD Demo — Claims & Fraud Streamer

Streams synthetic **workers' compensation claims** and **fraud detection events** into Snowflake using **Snowpipe Streaming V2**. Built for the WorkSafe Queensland demo on the `SFSEAPAC-AU_DEMO50` account.

## What It Streams

| Table | Description | ~Rate |
|---|---|---|
| `RAW.INCOMING_CLAIMS` | WorkCover compensation claims (injuries, lodgements, assessments, costs) | ~75% of events |
| `RAW.FRAUD_EVENTS` | Fraud detection alerts raised by rules engine on claims | ~25% of events |

The data is realistic to Queensland: 12 QLD regions, 40 real employers (BHP, QLD Health, Brisbane City Council, etc.), WorkCover industry groups, TOOCS injury classifications, and QLD hospitals.

---

## Prerequisites

- **Python 3.9+**
- **Snowflake account** with `ACCOUNTADMIN` (for initial setup)
- **OpenSSL** (for key generation)

---

## 1. Install Dependencies

```bash
cd worksafe_qld_demo/streamers

# Create a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate      # macOS / Linux
# .venv\Scripts\activate       # Windows

# Install packages
pip install -r requirements.txt
```

---

## 2. Generate RSA Key Pair

The streamer authenticates to Snowflake using RSA key-pair auth (no password).

```bash
cd keys

# Generate PKCS8 private key (no passphrase)
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -nocrypt -out worksafe_streamer_rsa_key.p8

# Extract public key
openssl rsa -in worksafe_streamer_rsa_key.p8 -pubout -out worksafe_streamer_rsa_key.pub

cd ..
```

---

## 3. Run the Snowflake DDL

Open a Snowflake worksheet (or use SnowSQL) and execute `ddl.sql`. This creates:

- **Database**: `WORKSAFE_QLD_DEMO`
- **Schema**: `RAW`
- **Tables**: `INCOMING_CLAIMS`, `FRAUD_EVENTS`
- **Pipes**: `INCOMING_CLAIMS_PIPE`, `FRAUD_EVENTS_PIPE`
- **Warehouse**: `WORKSAFE_WH` (XSMALL, auto-suspend 60s)
- **Role**: `WORKSAFE_STREAMING_ROLE`

Then **uncomment and run** the `CREATE USER` block at the bottom of `ddl.sql`, pasting your public key:

```sql
-- Copy the contents of worksafe_streamer_rsa_key.pub (the part between BEGIN/END markers)
CREATE USER IF NOT EXISTS WORKSAFE_STREAMING_SVC
    TYPE = SERVICE
    DEFAULT_ROLE = WORKSAFE_STREAMING_ROLE
    DEFAULT_WAREHOUSE = WORKSAFE_WH
    RSA_PUBLIC_KEY = 'MIIBIjANBg...your key here...';
GRANT ROLE WORKSAFE_STREAMING_ROLE TO USER WORKSAFE_STREAMING_SVC;
```

---

## 4. Configure `profile.json`

Edit `profile.json` and set the **absolute path** to your private key file:

```json
{
    "user": "WORKSAFE_STREAMING_SVC",
    "account": "SFSEAPAC-AU_DEMO50",
    "url": "https://sfseapac-au_demo50.snowflakecomputing.com:443",
    "private_key_file": "/absolute/path/to/keys/worksafe_streamer_rsa_key.p8",
    "role": "WORKSAFE_STREAMING_ROLE"
}
```

| Field | Description |
|---|---|
| `user` | The service user created in step 3 |
| `account` | Snowflake account identifier |
| `url` | Snowflake account URL (with port 443) |
| `private_key_file` | **Absolute path** to the `.p8` private key |
| `role` | The streaming role with INSERT + OPERATE grants |

---

## 5. Run the Streamer

### Continuous streaming (default)

```bash
python3 worksafe_streamer.py
```

Default: **500 events every 2 seconds** (~250/s throughput, ~75% claims, ~25% fraud).

### With an initial bulk load

```bash
python3 worksafe_streamer.py --initial-load 10000
```

Loads 10,000 events first, then continues streaming.

### Custom batch size and interval

```bash
python3 worksafe_streamer.py --batch-size 1000 --interval 1
```

### Environment variable overrides

```bash
BATCH_SIZE=200 BATCH_INTERVAL_SECONDS=5 python3 worksafe_streamer.py
```

| Variable | Default | Description |
|---|---|---|
| `SNOWFLAKE_DATABASE` | `WORKSAFE_QLD_DEMO` | Target database |
| `SNOWFLAKE_SCHEMA` | `RAW` | Target schema |
| `STREAMING_PROFILE` | `./profile.json` | Path to profile config |
| `BATCH_SIZE` | `500` | Events per batch |
| `BATCH_INTERVAL_SECONDS` | `2` | Seconds between batches |
| `POOL_SIZE` | `20000` | Size of synthetic worker pool |

### Stopping

Press **Ctrl+C** — the streamer will flush all pending data before exiting.

---

## 6. Verify Data

```sql
USE WAREHOUSE WORKSAFE_WH;

-- Check row counts
SELECT 'INCOMING_CLAIMS' AS TABLE_NAME, COUNT(*) AS ROWS FROM WORKSAFE_QLD_DEMO.RAW.INCOMING_CLAIMS
UNION ALL
SELECT 'FRAUD_EVENTS', COUNT(*) FROM WORKSAFE_QLD_DEMO.RAW.FRAUD_EVENTS;

-- Recent claims
SELECT CLAIM_NUMBER, WORKER_FIRST_NAME, WORKER_LAST_NAME, EMPLOYER_NAME,
       INJURY_TYPE, SEVERITY, CLAIM_STATUS, TOTAL_INCURRED
FROM WORKSAFE_QLD_DEMO.RAW.INCOMING_CLAIMS
ORDER BY EVENT_TIMESTAMP DESC
LIMIT 10;

-- Recent fraud alerts
SELECT FRAUD_EVENT_ID, CLAIM_NUMBER, FRAUD_TYPE, FRAUD_SUBTYPE,
       SEVERITY, CONFIDENCE_SCORE, INVESTIGATION_STATUS
FROM WORKSAFE_QLD_DEMO.RAW.FRAUD_EVENTS
ORDER BY EVENT_TIMESTAMP DESC
LIMIT 10;
```

---

## File Structure

```
worksafe_qld_demo/streamers/
├── README.md                   ← This file
├── ddl.sql                     ← Snowflake DDL (database, tables, pipes, role)
├── profile.json                ← Snowpipe Streaming connection config
├── requirements.txt            ← Python dependencies
├── worksafe_streamer.py        ← Main streamer script
├── claim_pool.py               ← Reference data & worker pool generator
└── keys/
    ├── worksafe_streamer_rsa_key.p8    ← Private key (generate in step 2)
    └── worksafe_streamer_rsa_key.pub   ← Public key (generate in step 2)
```

---

## Data Model

### INCOMING_CLAIMS

Workers' compensation claims lodged via WorkCover Queensland. Each row represents a claim event with:

- **Worker details**: name, DOB, gender, contact, location
- **Employer details**: name, ABN, industry, policy number
- **Injury details**: type (TOOCS classification), body location, mechanism, agency, severity
- **Claim details**: type, status, financial costs (weekly comp, medical, rehab, total incurred)
- **Assessment**: assessor, treating provider, work capacity, return-to-work date
- **Risk**: risk score (0-100), flagged status, flag reason

### FRAUD_EVENTS

Fraud detection alerts from a rules-based analytics engine. Each row represents a fraud alert with:

- **Linked claim**: claim ID/number, worker, employer, provider
- **Fraud classification**: type (Worker/Employer/Provider/Organised), subtype, severity
- **Detection**: rule ID/name/category, confidence score, anomaly indicators
- **Investigation**: status, investigator, financial impact
- **Resolution**: outcome, recovered amount, penalty, police referral

---

## Troubleshooting

| Issue | Fix |
|---|---|
| `ModuleNotFoundError: snowflake.ingest` | Run `pip install -r requirements.txt` in your venv |
| `Authentication failed` | Check `profile.json` — ensure `private_key_file` path is correct and absolute |
| `Pipe not found` | Run `ddl.sql` first to create pipes |
| `Insufficient privileges` | Ensure `WORKSAFE_STREAMING_ROLE` is granted to the service user |
| `Connection refused` | Check `url` in `profile.json` — must include `:443` |
