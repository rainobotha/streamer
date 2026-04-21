#!/usr/bin/env python3
"""
WorkSafe QLD Demo — Claims & Fraud Streamer (Snowpipe Streaming V2)
====================================================================
Streams synthetic workers' compensation claims and fraud detection events
into WORKSAFE_QLD_DEMO.RAW tables.

Uses a single StreamingIngestClient per table (pipe) with one channel each.

Usage:
    python3 worksafe_streamer.py
    python3 worksafe_streamer.py --initial-load 5000
    python3 worksafe_streamer.py --batch-size 500 --interval 2

Environment Variables:
    SNOWFLAKE_DATABASE          Default: WORKSAFE_QLD_DEMO
    SNOWFLAKE_SCHEMA            Default: RAW
    STREAMING_PROFILE           Path to profile.json (default: ./profile.json)
    BATCH_SIZE                  Events per batch (default: 500)
    BATCH_INTERVAL_SECONDS      Seconds between batches (default: 2)
    POOL_SIZE                   Worker pool size (default: 20000)
"""

import os
import json
import uuid
import time
import random
import signal
import sys
import argparse
from datetime import datetime, timedelta, date
from snowflake.ingest.streaming import StreamingIngestClient
from claim_pool import (
    build_worker_pool,
    QLD_REGIONS, INDUSTRIES, INJURY_TYPES, BODY_LOCATIONS, BODY_SIDES,
    MECHANISMS_OF_INJURY, AGENCIES_OF_INJURY,
    CLAIM_STATUSES, CLAIM_TYPES, WORK_CAPACITIES, SEVERITIES,
    LODGEMENT_CHANNELS, PROVIDER_TYPES, PROVIDER_NAMES, ASSESSORS,
    QLD_EMPLOYERS,
    FRAUD_TYPES, FRAUD_SEVERITIES, FRAUD_RULES,
    INVESTIGATION_STATUSES, RESOLUTION_OUTCOMES, INVESTIGATORS,
)

DATABASE = os.getenv("SNOWFLAKE_DATABASE", "WORKSAFE_QLD_DEMO")
SCHEMA = os.getenv("SNOWFLAKE_SCHEMA", "RAW")
PROFILE_JSON = os.getenv(
    "STREAMING_PROFILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json"),
)

BATCH_SIZE = int(os.getenv("BATCH_SIZE", "500"))
BATCH_INTERVAL = int(os.getenv("BATCH_INTERVAL_SECONDS", "2"))
POOL_SIZE = int(os.getenv("POOL_SIZE", "20000"))

TABLES = ["INCOMING_CLAIMS", "FRAUD_EVENTS"]

running = True

def signal_handler(sig, frame):
    global running
    print("\nShutting down gracefully...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def _weighted_choice(items_with_weights):
    if isinstance(items_with_weights[0], tuple):
        items = [i[:-1] if len(i) > 2 else i[:1] if len(i) == 2 else i for i in items_with_weights]
        weights = [i[-1] for i in items_with_weights]
    else:
        return random.choice(items_with_weights)
    chosen = random.choices(items, weights=weights, k=1)[0]
    return chosen if len(chosen) > 1 else chosen[0]


def _weighted_pick(items_with_weights):
    labels = [i[0] for i in items_with_weights]
    weights = [i[-1] for i in items_with_weights]
    return random.choices(labels, weights=weights, k=1)[0]


class ChannelPool:
    def __init__(self, profile_json, db, schema, tables):
        with open(profile_json) as f:
            self._props = json.load(f)
        self.clients = {}
        self.channels = {}
        self.offsets = {}
        for tbl in tables:
            pipe_name = f"{tbl}_PIPE"
            client = StreamingIngestClient(
                client_name=f"worksafe_{tbl.lower()}",
                db_name=db,
                schema_name=schema,
                pipe_name=pipe_name,
                properties=self._props,
            )
            ch, _ = client.open_channel(f"{tbl.lower()}_ch")
            self.clients[tbl] = client
            self.channels[tbl] = ch
            self.offsets[tbl] = 0
            print(f"    {tbl}: channel opened ({pipe_name})")

    def send(self, table, rows):
        if not rows:
            return 0
        ch = self.channels[table]
        start = self.offsets[table]
        end = start + len(rows)
        ch.append_rows(rows, start_offset_token=str(start), end_offset_token=str(end))
        self.offsets[table] = end
        return len(rows)

    def flush_and_close(self):
        for tbl in self.channels:
            self.channels[tbl].close(wait_for_flush=True, timeout_seconds=30)
            self.clients[tbl].close()
            print(f"    {tbl}: flushed (offset {self.offsets[tbl]:,})")


class WorkSafeEventGenerator:
    def __init__(self, workers):
        self.workers = workers
        self.claim_counter = 100000
        self.fraud_counter = 200000
        self.active_claims = {}

    def _next_claim_id(self):
        self.claim_counter += 1
        return f"CLM{self.claim_counter}"

    def _next_claim_number(self):
        return f"QW{random.randint(2024, 2026)}-{random.randint(100000, 999999)}"

    def _next_fraud_id(self):
        self.fraud_counter += 1
        return f"FRD{self.fraud_counter}"

    def generate_batch(self, size):
        claim_rows = []
        fraud_rows = []

        for _ in range(size):
            event = random.random()

            if event < 0.75:
                claim = self._gen_claim()
                claim_rows.append(claim)
                if random.random() < 0.08:
                    fraud_rows.append(self._gen_fraud_event(claim))
            else:
                if self.active_claims:
                    claim_id = random.choice(list(self.active_claims.keys()))
                    claim = self.active_claims[claim_id]
                    fraud_rows.append(self._gen_fraud_event(claim))
                else:
                    claim = self._gen_claim()
                    claim_rows.append(claim)

        return {
            "INCOMING_CLAIMS": claim_rows,
            "FRAUD_EVENTS": fraud_rows,
        }

    def _gen_claim(self):
        now = datetime.utcnow()
        worker = random.choice(self.workers)
        claim_id = self._next_claim_id()
        claim_number = self._next_claim_number()

        industry_name, _, subtypes = random.choices(
            INDUSTRIES, weights=[i[1] for i in INDUSTRIES], k=1
        )[0]

        injury_type_name, subtypes_inj, _ = random.choices(
            INJURY_TYPES, weights=[i[2] for i in INJURY_TYPES], k=1
        )[0]
        injury_subtype = random.choice(subtypes_inj)

        mechanism = _weighted_pick(MECHANISMS_OF_INJURY)
        agency = random.choice(AGENCIES_OF_INJURY)
        body_loc = random.choice(BODY_LOCATIONS)
        body_side = random.choice(BODY_SIDES)

        severity = _weighted_pick(SEVERITIES)
        claim_type = _weighted_pick(CLAIM_TYPES)
        claim_status = _weighted_pick(CLAIM_STATUSES)
        work_cap = _weighted_pick(WORK_CAPACITIES)
        channel = random.choice(LODGEMENT_CHANNELS)

        assessor = random.choice(ASSESSORS)
        provider_type = _weighted_pick(PROVIDER_TYPES)
        provider_name = random.choice(PROVIDER_NAMES)

        injury_offset = timedelta(days=random.randint(0, 30))
        injury_date = now - injury_offset
        lodgement_date = injury_date + timedelta(days=random.randint(0, 14))

        time_lost = 0
        if severity in ("Moderate", "Serious"):
            time_lost = random.randint(5, 90)
        elif severity == "Critical":
            time_lost = random.randint(30, 365)
        elif severity == "Fatal":
            time_lost = 0

        weekly_comp = round(random.uniform(800, 2500), 2) if time_lost > 0 else 0
        medical_costs = round(random.uniform(200, 15000), 2)
        rehab_costs = round(random.uniform(0, 8000), 2) if time_lost > 14 else 0
        total = round(weekly_comp * (time_lost / 7) + medical_costs + rehab_costs, 2)

        region = QLD_REGIONS.get(worker["REGION"], {})
        hospital = random.choice(region.get("hospitals", ["Unknown Hospital"]))

        rtw_date = None
        if claim_status in ("Settled", "Closed") and severity != "Fatal":
            rtw_date = (lodgement_date + timedelta(days=time_lost + random.randint(0, 14))).date().isoformat()

        risk_score = round(random.uniform(0, 100), 2)
        is_flagged = risk_score > 85
        flag_reason = None
        if is_flagged:
            flag_reason = random.choice([
                "High risk score", "Duplicate claim pattern",
                "Provider billing anomaly", "Inconsistent injury description",
                "Monday/Friday lodgement pattern", "Short policy tenure",
            ])

        claim = {
            "CLAIM_ID": claim_id,
            "CLAIM_NUMBER": claim_number,
            "WORKER_ID": worker["WORKER_ID"],
            "WORKER_FIRST_NAME": worker["WORKER_FIRST_NAME"],
            "WORKER_LAST_NAME": worker["WORKER_LAST_NAME"],
            "WORKER_DOB": worker["WORKER_DOB"].isoformat(),
            "WORKER_GENDER": worker["WORKER_GENDER"],
            "WORKER_PHONE": worker["WORKER_PHONE"],
            "WORKER_EMAIL": worker["WORKER_EMAIL"],
            "WORKER_POSTCODE": worker["WORKER_POSTCODE"],
            "WORKER_SUBURB": worker["WORKER_SUBURB"],
            "WORKER_STATE": "QLD",
            "EMPLOYER_ID": worker["EMPLOYER_ID"],
            "EMPLOYER_NAME": worker["EMPLOYER_NAME"],
            "EMPLOYER_ABN": worker["EMPLOYER_ABN"],
            "EMPLOYER_INDUSTRY": worker["EMPLOYER_INDUSTRY"],
            "EMPLOYER_POSTCODE": worker["EMPLOYER_POSTCODE"],
            "POLICY_NUMBER": f"POL{random.randint(100000, 999999)}",
            "INJURY_DATE": injury_date.isoformat(),
            "LODGEMENT_DATE": lodgement_date.isoformat(),
            "NOTIFICATION_DATE": (lodgement_date + timedelta(days=random.randint(0, 3))).isoformat(),
            "INJURY_TYPE": injury_type_name,
            "INJURY_SUBTYPE": injury_subtype,
            "BODY_LOCATION": body_loc,
            "BODY_SIDE": body_side,
            "MECHANISM_OF_INJURY": mechanism,
            "AGENCY_OF_INJURY": agency,
            "SEVERITY": severity,
            "CLAIM_TYPE": claim_type,
            "CLAIM_STATUS": claim_status,
            "WEEKLY_COMP_AMOUNT": weekly_comp,
            "MEDICAL_COSTS": medical_costs,
            "REHAB_COSTS": rehab_costs,
            "TOTAL_INCURRED": total,
            "TIME_LOST_DAYS": time_lost,
            "WORK_CAPACITY": work_cap,
            "RETURN_TO_WORK_DATE": rtw_date,
            "TREATING_PROVIDER": provider_name,
            "TREATING_PROVIDER_TYPE": provider_type,
            "HOSPITAL_NAME": hospital,
            "CLAIM_ASSESSOR_ID": assessor[0],
            "CLAIM_ASSESSOR_NAME": assessor[1],
            "LODGEMENT_CHANNEL": channel,
            "RISK_SCORE": risk_score,
            "IS_FLAGGED": is_flagged,
            "FLAG_REASON": flag_reason,
            "EVENT_TIMESTAMP": now.isoformat(),
            "RECORD_SOURCE": "STREAMING",
        }

        self.active_claims[claim_id] = claim
        if len(self.active_claims) > 5000:
            oldest = list(self.active_claims.keys())[0]
            del self.active_claims[oldest]

        return claim

    def _gen_fraud_event(self, claim):
        now = datetime.utcnow()
        fraud_type_name, subtypes, _ = random.choices(
            FRAUD_TYPES, weights=[f[2] for f in FRAUD_TYPES], k=1
        )[0]
        fraud_subtype = random.choice(subtypes)

        rule = random.choice(FRAUD_RULES)
        severity = random.choice(FRAUD_SEVERITIES)
        confidence = round(random.uniform(0.45, 0.99), 4)
        inv_status = _weighted_pick(INVESTIGATION_STATUSES)
        investigator = random.choice(INVESTIGATORS)

        financial_impact = round(claim.get("TOTAL_INCURRED", 5000) * random.uniform(0.3, 2.0), 2)

        resolution_ts = None
        resolution_outcome = None
        recovered = None
        penalty = None
        referred = False
        if inv_status.startswith("Closed") or inv_status == "Referred to Police":
            resolution_ts = (now + timedelta(days=random.randint(7, 120))).isoformat()
            resolution_outcome = random.choice(RESOLUTION_OUTCOMES)
            if "confirmed" in resolution_outcome.lower():
                recovered = round(financial_impact * random.uniform(0.1, 0.8), 2)
                penalty = round(random.uniform(500, 50000), 2)
            if "police" in inv_status.lower() or "prosecution" in resolution_outcome.lower():
                referred = True

        related = None
        if fraud_type_name == "Organised Fraud" or random.random() < 0.15:
            n_related = random.randint(2, 5)
            related = ",".join([f"CLM{random.randint(100000, self.claim_counter)}" for _ in range(n_related)])

        anomaly_indicators = random.choice([
            "Claim amount 2.5σ above industry mean",
            "3 claims from same address in 60 days",
            "Provider billed 4x industry average",
            "Worker observed performing physical activity on social media",
            "Employer ABN linked to 2 deregistered companies",
            "Treatment duration 180% of expected",
            "Monday lodgement + Friday injury + short tenure",
            "Same treating provider for 8 claims in network",
            "Wage declaration 45% below industry benchmark",
            "Identity match with known fraud ring member",
        ])

        return {
            "FRAUD_EVENT_ID": self._next_fraud_id(),
            "CLAIM_ID": claim["CLAIM_ID"],
            "CLAIM_NUMBER": claim["CLAIM_NUMBER"],
            "WORKER_ID": claim["WORKER_ID"],
            "WORKER_NAME": f"{claim['WORKER_FIRST_NAME']} {claim['WORKER_LAST_NAME']}",
            "EMPLOYER_ID": claim["EMPLOYER_ID"],
            "EMPLOYER_NAME": claim["EMPLOYER_NAME"],
            "PROVIDER_ID": f"PROV{random.randint(1000, 9999)}",
            "PROVIDER_NAME": claim.get("TREATING_PROVIDER", "Unknown"),
            "PROVIDER_TYPE": claim.get("TREATING_PROVIDER_TYPE", "Unknown"),
            "FRAUD_TYPE": fraud_type_name,
            "FRAUD_SUBTYPE": fraud_subtype,
            "SEVERITY": severity,
            "CONFIDENCE_SCORE": confidence,
            "RULE_ID": rule[0],
            "RULE_NAME": rule[1],
            "RULE_CATEGORY": rule[2],
            "TRIGGER_DETAILS": f"Rule {rule[0]} triggered: {fraud_subtype} detected for claim {claim['CLAIM_NUMBER']}",
            "RELATED_CLAIMS": related,
            "ANOMALY_INDICATORS": anomaly_indicators,
            "FINANCIAL_IMPACT": financial_impact,
            "INVESTIGATION_STATUS": inv_status,
            "INVESTIGATOR_ID": investigator[0],
            "INVESTIGATOR_NAME": investigator[1],
            "ALERT_TIMESTAMP": now.isoformat(),
            "INVESTIGATION_START": (now + timedelta(hours=random.randint(1, 48))).isoformat() if inv_status != "New Alert" else None,
            "RESOLUTION_TIMESTAMP": resolution_ts,
            "RESOLUTION_OUTCOME": resolution_outcome,
            "RECOVERED_AMOUNT": recovered,
            "PENALTY_AMOUNT": penalty,
            "REFERRED_TO_POLICE": referred,
            "DESCRIPTION": f"{fraud_type_name}: {fraud_subtype}. {anomaly_indicators}",
            "EVENT_TIMESTAMP": now.isoformat(),
            "RECORD_SOURCE": "STREAMING",
        }


def main():
    global running, BATCH_SIZE, BATCH_INTERVAL

    parser = argparse.ArgumentParser(description="WorkSafe QLD Claims & Fraud Streamer")
    parser.add_argument("--initial-load", type=int, default=0, help="Number of initial records to load")
    parser.add_argument("--batch-size", type=int, default=None, help="Override BATCH_SIZE env var")
    parser.add_argument("--interval", type=int, default=None, help="Override BATCH_INTERVAL_SECONDS env var")
    args = parser.parse_args()

    if args.batch_size:
        BATCH_SIZE = args.batch_size
    if args.interval:
        BATCH_INTERVAL = args.interval

    print("=" * 70)
    print("  WorkSafe QLD Demo — Claims & Fraud Streamer (Snowpipe Streaming V2)")
    print("  2 pipes: INCOMING_CLAIMS, FRAUD_EVENTS")
    print("=" * 70)
    print(f"  Database:  {DATABASE}.{SCHEMA}")
    print(f"  Batch:     {BATCH_SIZE} events / {BATCH_INTERVAL}s")
    print(f"  Profile:   {PROFILE_JSON}")
    if args.initial_load > 0:
        print(f"  Init load: {args.initial_load:,} records")
    print("=" * 70)

    os.environ["SS_LOG_LEVEL"] = "warn"

    print("\n  Building worker pool...")
    workers = build_worker_pool(POOL_SIZE)
    gen = WorkSafeEventGenerator(workers)

    print("  Opening streaming channels...")
    pool = ChannelPool(PROFILE_JSON, DATABASE, SCHEMA, TABLES)

    totals = {t: 0 for t in TABLES}

    if args.initial_load > 0:
        print(f"\n  Initial load: {args.initial_load:,} records...")
        loaded = 0
        while loaded < args.initial_load and running:
            chunk = min(1000, args.initial_load - loaded)
            batch = gen.generate_batch(chunk)
            for tbl, rows in batch.items():
                n = pool.send(tbl, rows)
                totals[tbl] += n
            loaded += chunk
            if loaded % 5000 == 0 or loaded >= args.initial_load:
                print(f"    Init: {loaded:>8,} / {args.initial_load:,}")
        print("  Initial load complete.\n")

    print("  Streaming started. Press Ctrl+C to stop.\n")
    batch_num = 0

    while running:
        batch_num += 1
        batch = gen.generate_batch(BATCH_SIZE)
        total_events = 0
        try:
            for tbl, rows in batch.items():
                n = pool.send(tbl, rows)
                totals[tbl] += n
                total_events += n

            grand_total = sum(totals.values())
            claims_total = totals["INCOMING_CLAIMS"]
            fraud_total = totals["FRAUD_EVENTS"]
            print(
                f"  Batch {batch_num:>5d} | "
                f"Claims: {claims_total:>8,}  Fraud: {fraud_total:>6,}  "
                f"(total: {grand_total:>10,}) | "
                f"{datetime.now().strftime('%H:%M:%S')}"
            )
        except Exception as e:
            print(f"  ERROR in batch {batch_num}: {e}")
        if running:
            time.sleep(BATCH_INTERVAL)

    print(f"\n{'=' * 70}")
    print("  Flushing channels...")
    pool.flush_and_close()
    for tbl in TABLES:
        print(f"    {tbl}: {totals[tbl]:,} events")
    print(f"  Grand total: {sum(totals.values()):,}")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
