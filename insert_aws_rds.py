"""
setup_and_seed_db.py
────────────────────
Creates and seeds:
  • customers      – id, name, email, phone, created_at
  • orders         – order_id (ORD-XXXX), ..., customer_id, status, follow_up_preference
  • orders_phases  – linked to orders via order_id

7 orders total → 6 active  |  1 completed
Follow-up split (active): 2 mail | 2 call | 2 web crawling
Completed order            : 1 mail

Run:
  pip install psycopg2-binary
  python setup_and_seed_db.py
"""

import psycopg2
import psycopg2.extras
import json

# ─── CONNECTION ────────────────────────────────────────────────────────────────
DB_CONFIG = dict(
    host     = "database-1.cfrdsrbcnd7q.us-east-1.rds.amazonaws.com",
    port     = 5432,
    dbname   = "postgres",
    user     = "Innovation",
    password = "Innovation939",

)

# ─── DDL ───────────────────────────────────────────────────────────────────────
DDL = """
-- ── 1. CUSTOMERS ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS customers (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(150)  NOT NULL,
    email       VARCHAR(255)  UNIQUE NOT NULL,
    phone       VARCHAR(30),
    created_at  TIMESTAMP     NOT NULL DEFAULT NOW()
);

-- ── 2. ORDERS ─────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
    order_id             VARCHAR(10)   PRIMARY KEY,          -- e.g. ORD-7865
    manufacturer_name    VARCHAR(255)  NOT NULL,
    callback_number      VARCHAR(30),
    source_url           TEXT,
    email_address        VARCHAR(255),
    login_username       VARCHAR(150),
    password             TEXT,
    customer_id          INTEGER       REFERENCES customers(id) ON DELETE SET NULL,
    status               VARCHAR(20)   NOT NULL DEFAULT 'active'
                             CHECK (status IN ('active', 'completed')),
    follow_up_preference VARCHAR(30)   NOT NULL
                             CHECK (follow_up_preference IN ('mail', 'call', 'web crawling')),
    created_at           TIMESTAMP     NOT NULL DEFAULT NOW()
);

-- ── 3. ORDERS_PHASES ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders_phases (
    id              SERIAL       PRIMARY KEY,
    order_id        VARCHAR(10)  NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    phase_01_status VARCHAR(20)  DEFAULT 'waiting',
    phase_01_events JSONB        DEFAULT '[]',
    phase_02_status VARCHAR(20)  DEFAULT 'waiting',
    phase_02_events JSONB        DEFAULT '[]',
    phase_03_status VARCHAR(20)  DEFAULT 'waiting',
    phase_03_events JSONB        DEFAULT '[]',
    phase_04_status VARCHAR(20)  DEFAULT 'waiting',
    phase_04_events JSONB        DEFAULT '[]',
    phase_05_status VARCHAR(20)  DEFAULT 'waiting',
    phase_05_events JSONB        DEFAULT '[]',
    updated_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (order_id)
);

-- Auto-insert an orders_phases row whenever an order is created
CREATE OR REPLACE FUNCTION create_order_phases()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO orders_phases (order_id)
    VALUES (NEW.order_id)
    ON CONFLICT (order_id) DO NOTHING;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_create_order_phases ON orders;
CREATE TRIGGER trg_create_order_phases
AFTER INSERT ON orders
FOR EACH ROW EXECUTE FUNCTION create_order_phases();
"""

# ─── CUSTOMERS ─────────────────────────────────────────────────────────────────
CUSTOMERS = [
    # (name, email, phone, created_at)
    ("Alice Johnson",   "custywork@gmail.com",       "+1-555-0101", "2026-02-27 09:41:24"),
    ("Bob Martinez",    "bob.martinez@outlook.com",  "+1-555-0202", "2026-02-20 14:15:00"),
    ("Carol Singh",     "carol.singh@techcorp.io",   "+1-555-0303", "2026-02-18 10:00:00"),
    ("David Chen",      "david.chen@fleetops.com",   "+1-555-0404", "2026-02-15 08:30:00"),
    ("Emma Nguyen",     "emma.nguyen@autohub.net",   "+1-555-0505", "2026-02-10 11:45:00"),
]

# ─── PHASE HELPERS ─────────────────────────────────────────────────────────────
def phase_completed(events_with_dates):
    """Build a completed phase with actual & projected dates."""
    return {
        "status": "completed",
        "events": [
            {"event_name": name, "actual_date": d, "projected_date": d, "status": "completed"}
            for name, d in events_with_dates
        ]
    }

def phase_inprogress(completed_events, current_event, waiting_events):
    events = [
        {"event_name": name, "actual_date": d, "projected_date": d, "status": "completed"}
        for name, d in completed_events
    ]
    c_name, c_proj = current_event
    events.append({"event_name": c_name, "actual_date": None, "projected_date": c_proj, "status": "current"})
    for name, proj in waiting_events:
        events.append({"event_name": name, "actual_date": None, "projected_date": proj, "status": "waiting"})
    return {"status": "inprogress", "events": events}

def phase_waiting(events_with_proj):
    return {
        "status": "waiting",
        "events": [
            {"event_name": name, "actual_date": None, "projected_date": d, "status": "waiting"}
            for name, d in events_with_proj
        ]
    }

def phases_all_completed(p1_dates, p2_dates, p3_dates, p4_dates, p5_dates):
    return {
        "phase_01": phase_completed(p1_dates),
        "phase_02": phase_completed(p2_dates),
        "phase_03": phase_completed(p3_dates),
        "phase_04": phase_completed(p4_dates),
        "phase_05": phase_completed(p5_dates),
    }

# ─── ORDERS ────────────────────────────────────────────────────────────────────
# (order_id, manufacturer, callback, url, email, username, password,
#  customer_id_idx,  status, follow_up, phases_dict)
#
# customer_id_idx is 0-based index into CUSTOMERS list → resolved after INSERT

ORDERS = [
    # ── ORD-0001  active | mail ─────────────────────────────────────────────
    (
        "ORD-7865", "Tesla Motors Inc.", "+1-800-555-0101",
        "https://orders.tesla.com/fleet/2026", "fleet@teslamotors.com",
        "tesla_fleet_admin", "Tesla@2026!",
        0, "active", "mail",
        {
            "phase_01": phase_completed([
                ("ORDER SUBMITTED",   "2026-01-05"),
                ("ACCEPTED / CONFIRMED", "2026-01-10"),
            ]),
            "phase_02": phase_completed([
                ("SCHEDULED BUILD",   "2026-01-15"),
                ("IN PRODUCTION",     "2026-01-20"),
                ("BUILT / RELEASED",  "2026-01-25"),
            ]),
            "phase_03": phase_inprogress(
                completed_events=[
                    ("IN TRANSIT TO DEALER", "2026-01-30"),
                    ("AT DEALER",            "2026-02-02"),
                    ("SENT TO UPFITTER",     "2026-02-05"),
                ],
                current_event=("UPFIT IN PROGRESS", "2026-02-06"),
                waiting_events=[("UPFIT COMPLETE", "2026-02-08")],
            ),
            "phase_04": phase_waiting([
                ("READY FOR PICKUP",  "2026-02-10"),
                ("PICKUP SCHEDULED",  "2026-02-12"),
                ("PICKED UP",         "2026-02-14"),
            ]),
            "phase_05": phase_waiting([
                ("IN TRANSIT TO DELIVERY", "2026-02-16"),
                ("DELIVERED",              "2026-02-18"),
                ("CLOSED",                 "2026-02-20"),
            ]),
        }
    ),

    # ── ORD-0002  active | mail ─────────────────────────────────────────────
    (
        "ORD-3412", "Ford Motor Company", "+1-800-555-0202",
        "https://fleet.ford.com/commercial/2026", "commercial@fordfleet.com",
        "ford_commercial_ops", "Ford@2026!",
        1, "active", "mail",
        {
            "phase_01": phase_completed([
                ("ORDER SUBMITTED",      "2026-01-08"),
                ("ACCEPTED / CONFIRMED", "2026-01-12"),
            ]),
            "phase_02": phase_completed([
                ("SCHEDULED BUILD",  "2026-01-18"),
                ("IN PRODUCTION",    "2026-01-22"),
                ("BUILT / RELEASED", "2026-01-28"),
            ]),
            "phase_03": phase_inprogress(
                completed_events=[
                    ("IN TRANSIT TO DEALER", "2026-02-01"),
                    ("AT DEALER",            "2026-02-04"),
                    ("SENT TO UPFITTER",     "2026-02-07"),
                ],
                current_event=("UPFIT IN PROGRESS", "2026-02-10"),
                waiting_events=[("UPFIT COMPLETE", "2026-02-13")],
            ),
            "phase_04": phase_waiting([
                ("READY FOR PICKUP",  "2026-02-15"),
                ("PICKUP SCHEDULED",  "2026-02-17"),
                ("PICKED UP",         "2026-02-19"),
            ]),
            "phase_05": phase_waiting([
                ("IN TRANSIT TO DELIVERY", "2026-02-21"),
                ("DELIVERED",              "2026-02-23"),
                ("CLOSED",                 "2026-02-25"),
            ]),
        }
    ),

    # ── ORD-0003  active | call ─────────────────────────────────────────────
    (
        "ORD-9241", "General Motors LLC", "+1-800-555-0303",
        "https://fleet.gm.com/orders/2026", "gm.fleet@gm.com",
        "gm_fleet_ops", "GM@2026!",
        2, "active", "call",
        {
            "phase_01": phase_completed([
                ("ORDER SUBMITTED",      "2026-01-10"),
                ("ACCEPTED / CONFIRMED", "2026-01-14"),
            ]),
            "phase_02": phase_inprogress(
                completed_events=[
                    ("SCHEDULED BUILD", "2026-01-20"),
                    ("IN PRODUCTION",   "2026-01-25"),
                ],
                current_event=("BUILT / RELEASED", "2026-02-01"),
                waiting_events=[],
            ),
            "phase_03": phase_waiting([
                ("IN TRANSIT TO DEALER", "2026-02-05"),
                ("AT DEALER",            "2026-02-08"),
                ("SENT TO UPFITTER",     "2026-02-10"),
                ("UPFIT IN PROGRESS",    "2026-02-12"),
                ("UPFIT COMPLETE",       "2026-02-15"),
            ]),
            "phase_04": phase_waiting([
                ("READY FOR PICKUP",  "2026-02-17"),
                ("PICKUP SCHEDULED",  "2026-02-19"),
                ("PICKED UP",         "2026-02-21"),
            ]),
            "phase_05": phase_waiting([
                ("IN TRANSIT TO DELIVERY", "2026-02-23"),
                ("DELIVERED",              "2026-02-25"),
                ("CLOSED",                 "2026-02-27"),
            ]),
        }
    ),

    # ── ORD-0004  active | call ─────────────────────────────────────────────
    (
        "ORD-5583", "Stellantis NV", "+1-800-555-0404",
        "https://fleet.stellantis.com/orders/2026", "fleet@stellantis.com",
        "stellantis_fleet", "Stellantis@2026!",
        3, "active", "call",
        {
            "phase_01": phase_completed([
                ("ORDER SUBMITTED",      "2026-01-12"),
                ("ACCEPTED / CONFIRMED", "2026-01-16"),
            ]),
            "phase_02": phase_completed([
                ("SCHEDULED BUILD",  "2026-01-22"),
                ("IN PRODUCTION",    "2026-01-27"),
                ("BUILT / RELEASED", "2026-02-02"),
            ]),
            "phase_03": phase_inprogress(
                completed_events=[
                    ("IN TRANSIT TO DEALER", "2026-02-05"),
                    ("AT DEALER",            "2026-02-08"),
                ],
                current_event=("SENT TO UPFITTER", "2026-02-11"),
                waiting_events=[
                    ("UPFIT IN PROGRESS", "2026-02-13"),
                    ("UPFIT COMPLETE",    "2026-02-16"),
                ],
            ),
            "phase_04": phase_waiting([
                ("READY FOR PICKUP",  "2026-02-18"),
                ("PICKUP SCHEDULED",  "2026-02-20"),
                ("PICKED UP",         "2026-02-22"),
            ]),
            "phase_05": phase_waiting([
                ("IN TRANSIT TO DELIVERY", "2026-02-24"),
                ("DELIVERED",              "2026-02-26"),
                ("CLOSED",                 "2026-02-28"),
            ]),
        }
    ),

    # ── ORD-0005  active | web crawling ────────────────────────────────────
    (
        "ORD-6174", "Rivian Automotive", "+1-800-555-0505",
        "https://fleet.rivian.com/orders/2026", "fleet@rivian.com",
        "rivian_fleet_admin", "Rivian@2026!",
        4, "active", "web crawling",
        {
            "phase_01": phase_completed([
                ("ORDER SUBMITTED",      "2026-01-15"),
                ("ACCEPTED / CONFIRMED", "2026-01-18"),
            ]),
            "phase_02": phase_completed([
                ("SCHEDULED BUILD",  "2026-01-24"),
                ("IN PRODUCTION",    "2026-01-29"),
                ("BUILT / RELEASED", "2026-02-03"),
            ]),
            "phase_03": phase_completed([
                ("IN TRANSIT TO DEALER", "2026-02-06"),
                ("AT DEALER",            "2026-02-09"),
                ("SENT TO UPFITTER",     "2026-02-11"),
                ("UPFIT IN PROGRESS",    "2026-02-13"),
                ("UPFIT COMPLETE",       "2026-02-16"),
            ]),
            "phase_04": phase_inprogress(
                completed_events=[
                    ("READY FOR PICKUP", "2026-02-18"),
                ],
                current_event=("PICKUP SCHEDULED", "2026-02-20"),
                waiting_events=[("PICKED UP", "2026-02-22")],
            ),
            "phase_05": phase_waiting([
                ("IN TRANSIT TO DELIVERY", "2026-02-24"),
                ("DELIVERED",              "2026-02-26"),
                ("CLOSED",                 "2026-02-28"),
            ]),
        }
    ),

    # ── ORD-0006  active | web crawling ────────────────────────────────────
    (
        "ORD-2938", "Lucid Motors", "+1-800-555-0606",
        "https://fleet.lucidmotors.com/orders/2026", "fleet@lucidmotors.com",
        "lucid_fleet_admin", "Lucid@2026!",
        0, "active", "web crawling",
        {
            "phase_01": phase_inprogress(
                completed_events=[
                    ("ORDER SUBMITTED", "2026-02-10"),
                ],
                current_event=("ACCEPTED / CONFIRMED", "2026-02-14"),
                waiting_events=[],
            ),
            "phase_02": phase_waiting([
                ("SCHEDULED BUILD",  "2026-02-18"),
                ("IN PRODUCTION",    "2026-02-22"),
                ("BUILT / RELEASED", "2026-02-26"),
            ]),
            "phase_03": phase_waiting([
                ("IN TRANSIT TO DEALER", "2026-03-01"),
                ("AT DEALER",            "2026-03-04"),
                ("SENT TO UPFITTER",     "2026-03-06"),
                ("UPFIT IN PROGRESS",    "2026-03-08"),
                ("UPFIT COMPLETE",       "2026-03-11"),
            ]),
            "phase_04": phase_waiting([
                ("READY FOR PICKUP",  "2026-03-13"),
                ("PICKUP SCHEDULED",  "2026-03-15"),
                ("PICKED UP",         "2026-03-17"),
            ]),
            "phase_05": phase_waiting([
                ("IN TRANSIT TO DELIVERY", "2026-03-19"),
                ("DELIVERED",              "2026-03-21"),
                ("CLOSED",                 "2026-03-23"),
            ]),
        }
    ),

    # ── ORD-0007  COMPLETED | mail ──────────────────────────────────────────
    (
        "ORD-4756", "BMW Group NA", "+1-800-555-0707",
        "https://fleet.bmwusa.com/orders/2025", "fleet@bmwusa.com",
        "bmw_fleet_admin", "BMW@2025!",
        1, "completed", "mail",
        phases_all_completed(
            p1_dates=[
                ("ORDER SUBMITTED",      "2025-10-01"),
                ("ACCEPTED / CONFIRMED", "2025-10-05"),
            ],
            p2_dates=[
                ("SCHEDULED BUILD",  "2025-10-10"),
                ("IN PRODUCTION",    "2025-10-15"),
                ("BUILT / RELEASED", "2025-10-20"),
            ],
            p3_dates=[
                ("IN TRANSIT TO DEALER", "2025-10-23"),
                ("AT DEALER",            "2025-10-26"),
                ("SENT TO UPFITTER",     "2025-10-28"),
                ("UPFIT IN PROGRESS",    "2025-10-30"),
                ("UPFIT COMPLETE",       "2025-11-02"),
            ],
            p4_dates=[
                ("READY FOR PICKUP",  "2025-11-04"),
                ("PICKUP SCHEDULED",  "2025-11-06"),
                ("PICKED UP",         "2025-11-08"),
            ],
            p5_dates=[
                ("IN TRANSIT TO DELIVERY", "2025-11-10"),
                ("DELIVERED",              "2025-11-12"),
                ("CLOSED",                 "2025-11-14"),
            ],
        )
    ),
]


# ─── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    print("🔌  Connecting to AWS RDS …")
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=psycopg2.extras.RealDictCursor)
    conn.autocommit = False
    cur = conn.cursor()

    # ── DDL ──────────────────────────────────────────────────────────────────
    print("🔧  Running DDL …")
    cur.execute(DDL)

    # ── CUSTOMERS ────────────────────────────────────────────────────────────
    print("\n👤  Inserting customers …")
    customer_ids = []
    for name, email, phone, created_at in CUSTOMERS:
        cur.execute("""
            INSERT INTO customers (name, email, phone, created_at)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (email) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
        """, (name, email, phone, created_at))
        cid = cur.fetchone()["id"]
        customer_ids.append(cid)
        print(f"   ✅  {name}  →  id={cid}")

    # ── ORDERS + PHASES ──────────────────────────────────────────────────────
    print("\n📦  Inserting orders & phases …")
    for row in ORDERS:
        (oid, mfr, cb, url, email, uname, pwd,
         cust_idx, status, followup, phases) = row

        real_cust_id = customer_ids[cust_idx]

        # Insert order (trigger auto-creates the phases row)
        cur.execute("""
            INSERT INTO orders (
                order_id, manufacturer_name, callback_number, source_url,
                email_address, login_username, password,
                customer_id, status, follow_up_preference
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (order_id) DO NOTHING
        """, (oid, mfr, cb, url, email, uname, pwd,
              real_cust_id, status, followup))

        # Upsert phases
        cur.execute("""
            INSERT INTO orders_phases (
                order_id,
                phase_01_status, phase_01_events,
                phase_02_status, phase_02_events,
                phase_03_status, phase_03_events,
                phase_04_status, phase_04_events,
                phase_05_status, phase_05_events,
                updated_at
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, NOW())
            ON CONFLICT (order_id) DO UPDATE SET
                phase_01_status = EXCLUDED.phase_01_status,
                phase_01_events = EXCLUDED.phase_01_events,
                phase_02_status = EXCLUDED.phase_02_status,
                phase_02_events = EXCLUDED.phase_02_events,
                phase_03_status = EXCLUDED.phase_03_status,
                phase_03_events = EXCLUDED.phase_03_events,
                phase_04_status = EXCLUDED.phase_04_status,
                phase_04_events = EXCLUDED.phase_04_events,
                phase_05_status = EXCLUDED.phase_05_status,
                phase_05_events = EXCLUDED.phase_05_events,
                updated_at      = NOW()
        """, (
            oid,
            phases["phase_01"]["status"], json.dumps(phases["phase_01"]["events"]),
            phases["phase_02"]["status"], json.dumps(phases["phase_02"]["events"]),
            phases["phase_03"]["status"], json.dumps(phases["phase_03"]["events"]),
            phases["phase_04"]["status"], json.dumps(phases["phase_04"]["events"]),
            phases["phase_05"]["status"], json.dumps(phases["phase_05"]["events"]),
        ))
        print(f"   ✅  {oid}  [{status:9s}] [{followup:12s}]  →  {mfr}")

    conn.commit()
    cur.close()
    conn.close()

    print("\n🎉  Done!  Summary:")
    print("   • customers   : 5 rows")
    print("   • orders      : 7 rows  (6 active | 1 completed)  IDs: ORD-7865 … ORD-4756")
    print("   • follow-up   : 3 mail | 2 call | 2 web crawling")
    print("   • orders_phases: 7 rows (one per order)")


if __name__ == "__main__":
    main()