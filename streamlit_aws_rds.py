"""
Fleet Order Management Dashboard
Run:  streamlit run app.py
Deps: pip install streamlit psycopg2-binary pandas
"""

import streamlit as st
import psycopg2
import psycopg2.extras
import pandas as pd
import json

# ─── PAGE CONFIG ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Fleet Order Management",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── GLOBAL CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;0,700&family=DM+Mono:wght@400;500&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
[data-testid="stSidebar"] { background:#0f1117 !important; border-right:1px solid #1e2130; }
[data-testid="stSidebar"] * { color:#e2e8f0 !important; }
.main .block-container { padding-top:2rem; padding-bottom:3rem; }
.sec-header {
    font-size:1.3rem; font-weight:700; color:#f1f5f9;
    border-left:4px solid #3b82f6; padding-left:12px;
    margin-bottom:16px; margin-top:8px;
}
.kpi-card {
    background:linear-gradient(135deg,#1a1f2e,#141824);
    border:1px solid #2a2f42; border-radius:16px;
    padding:22px 24px; text-align:center;
}
.kpi-num   { font-size:2.4rem; font-weight:700; color:#60a5fa; line-height:1; }
.kpi-label { font-size:.75rem; color:#64748b; text-transform:uppercase;
             letter-spacing:.12em; margin-top:6px; font-weight:600; }
div.stButton > button {
    border-radius:8px !important; font-weight:600 !important;
    font-family:'DM Sans',sans-serif !important;
}
hr { border-color:#1e2130 !important; }
</style>
""", unsafe_allow_html=True)

# ─── DB ───────────────────────────────────────────────────────────────────────
DB_CONFIG = dict(
    host="database-1.cfrdsrbcnd7q.us-east-1.rds.amazonaws.com",
    port=5432, dbname="postgres",
    user="Innovation", password="Innovation939",
)

@st.cache_resource
def get_conn():
    return psycopg2.connect(**DB_CONFIG, cursor_factory=psycopg2.extras.RealDictCursor)

def run_query(sql, params=None, fetch=True):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        if fetch:
            rows = cur.fetchall()
            cur.close()
            return [dict(r) for r in rows]
        conn.commit()
        cur.close()
        return True
    except Exception as e:
        conn.rollback()
        st.error(f"DB Error: {e}")
        return None

def parse_events(raw):
    if not raw:
        return []
    if isinstance(raw, list):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return []

# ─── CONSTANTS ────────────────────────────────────────────────────────────────
PHASE_LABELS = {
    "phase_01": "Phase 01 — Ordering",
    "phase_02": "Phase 02 — Factory",
    "phase_03": "Phase 03 — Upfitting",
    "phase_04": "Phase 04 — Logistics",
    "phase_05": "Phase 05 — Handover",
}
STATUS_OPTS    = ["waiting", "inprogress", "completed"]
FOLLOWUP_OPTS  = ["mail", "call", "web crawling"]
ORDER_STATUS   = ["active", "completed"]
EV_STATUS_OPTS = ["completed", "current", "waiting"]

PHASE_STATUS_STYLE = {
    "completed":  ("background:#14532d; color:#86efac;",  "COMPLETED"),
    "inprogress": ("background:#1e3a5f; color:#60a5fa;",  "IN PROGRESS"),
    "waiting":    ("background:#1e293b; color:#64748b;",  "WAITING"),
}
EV_DOT_COLOR = {
    "completed": "#22c55e",
    "current":   "#3b82f6",
    "waiting":   "#334155",
}
EV_TEXT_COLOR = {
    "completed": "#d1fae5",
    "current":   "#93c5fd",
    "waiting":   "#64748b",
}

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🚗 Fleet Manager")
    st.markdown("---")
    page = st.radio(
        "nav", ["📊 Dashboard", "📦 Orders", "👤 Customers", "🔄 Phases"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.caption("Fleet Order Management v1.0")

# ═══════════════════════════════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
if page == "📊 Dashboard":
    st.markdown("<div class='sec-header'>Fleet Dashboard</div>", unsafe_allow_html=True)

    orders    = run_query("SELECT * FROM orders") or []
    customers = run_query("SELECT * FROM customers") or []

    total     = len(orders)
    active    = sum(1 for o in orders if o["status"] == "active")
    completed = sum(1 for o in orders if o["status"] == "completed")
    cust_cnt  = len(customers)

    c1, c2, c3, c4 = st.columns(4)
    for col, num, label in [
        (c1, total,     "Total Orders"),
        (c2, active,    "Active Orders"),
        (c3, completed, "Completed"),
        (c4, cust_cnt,  "Customers"),
    ]:
        col.markdown(
            "<div class='kpi-card'>"
            "<div class='kpi-num'>" + str(num) + "</div>"
            "<div class='kpi-label'>" + label + "</div>"
            "</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<div class='sec-header'>Follow-up Breakdown</div>", unsafe_allow_html=True)

    mail_c = sum(1 for o in orders if o["follow_up_preference"] == "mail")
    call_c = sum(1 for o in orders if o["follow_up_preference"] == "call")
    web_c  = sum(1 for o in orders if o["follow_up_preference"] == "web crawling")

    fc1, fc2, fc3 = st.columns(3)
    for col, num, label, color in [
        (fc1, mail_c, "Mail",         "#60a5fa"),
        (fc2, call_c, "Call",          "#34d399"),
        (fc3, web_c,  "Web Crawling",  "#f59e0b"),
    ]:
        col.markdown(
            "<div class='kpi-card'>"
            "<div class='kpi-num' style='color:" + color + "'>" + str(num) + "</div>"
            "<div class='kpi-label'>" + label + "</div>"
            "</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<div class='sec-header'>All Orders</div>", unsafe_allow_html=True)
    if orders:
        df = pd.DataFrame(orders)[["order_id","manufacturer_name","customer_id","status","follow_up_preference","created_at"]]
        df.columns = ["Order ID","Manufacturer","Customer ID","Status","Follow-up","Created At"]
        st.dataframe(df, use_container_width=True, hide_index=True)

# ═══════════════════════════════════════════════════════════════════════════════
# ORDERS
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "📦 Orders":
    st.markdown("<div class='sec-header'>Orders Management</div>", unsafe_allow_html=True)
    tab_view, tab_add = st.tabs(["📋 View & Edit", "➕ Add New Order"])

    with tab_view:
        orders = run_query("SELECT * FROM orders ORDER BY created_at DESC") or []

        if not orders:
            st.info("No orders found.")
        else:
            df = pd.DataFrame(orders)[["order_id","manufacturer_name","customer_id","status","follow_up_preference","created_at"]]
            df.columns = ["Order ID","Manufacturer","Customer ID","Status","Follow-up","Created At"]
            st.dataframe(df, use_container_width=True, hide_index=True)

            st.markdown("---")
            st.markdown("#### Edit / Delete an Order")

            sel_id  = st.selectbox("Select Order", [o["order_id"] for o in orders])
            sel     = next(o for o in orders if o["order_id"] == sel_id)
            custs   = run_query("SELECT id, name FROM customers ORDER BY name") or []
            cust_map   = {c["name"]: c["id"] for c in custs}
            cust_names = list(cust_map.keys())
            cur_cust   = sel.get("customer_name") or (cust_names[0] if cust_names else "")
            if cur_cust not in cust_names and cust_names:
                cur_cust = cust_names[0]

            with st.form("edit_order"):
                st.info("**Order ID:** `" + sel_id + "`  *(read-only)*")
                col1, col2 = st.columns(2)
                with col1:
                    mfr    = st.text_input("Manufacturer Name",  value=sel["manufacturer_name"])
                    cb     = st.text_input("Callback Number",     value=sel["callback_number"] or "")
                    url    = st.text_input("Source URL",          value=sel["source_url"] or "")
                    email  = st.text_input("Email Address",       value=sel["email_address"] or "")
                with col2:
                    uname  = st.text_input("Login Username",      value=sel["login_username"] or "")
                    pwd    = st.text_input("Password",            value=sel["password"] or "", type="password")
                    status = st.selectbox("Status",               ORDER_STATUS, index=ORDER_STATUS.index(sel["status"]))
                    fu     = st.selectbox("Follow-up Preference", FOLLOWUP_OPTS, index=FOLLOWUP_OPTS.index(sel["follow_up_preference"]))
                    cust_sel = st.selectbox("Customer", cust_names, index=cust_names.index(cur_cust) if cur_cust in cust_names else 0)

                bc1, bc2   = st.columns(2)
                save_btn   = bc1.form_submit_button("Save Changes",  use_container_width=True, type="primary")
                delete_btn = bc2.form_submit_button("Delete Order",  use_container_width=True)

            if save_btn:
                run_query("""
                    UPDATE orders SET
                        manufacturer_name=%s, callback_number=%s, source_url=%s,
                        email_address=%s, login_username=%s, password=%s,
                        status=%s, follow_up_preference=%s, customer_id=%s
                    WHERE order_id=%s
                """, (mfr, cb, url, email, uname, pwd, status, fu, cust_map[cust_sel], sel_id), fetch=False)
                st.success("Order " + sel_id + " updated!")
                st.rerun()
            if delete_btn:
                run_query("DELETE FROM orders WHERE order_id=%s", (sel_id,), fetch=False)
                st.success("Order " + sel_id + " deleted.")
                st.rerun()

    with tab_add:
        st.markdown("#### Create New Order")
        custs2    = run_query("SELECT id, name FROM customers ORDER BY name") or []
        cust_map2 = {c["name"]: c["id"] for c in custs2}

        with st.form("add_order"):
            col1, col2 = st.columns(2)
            with col1:
                new_oid   = st.text_input("Order ID (e.g. ORD-5129)")
                new_mfr   = st.text_input("Manufacturer Name")
                new_cb    = st.text_input("Callback Number")
                new_url   = st.text_input("Source URL")
                new_email = st.text_input("Email Address")
            with col2:
                new_uname  = st.text_input("Login Username")
                new_pwd    = st.text_input("Password", type="password")
                new_status = st.selectbox("Status",               ORDER_STATUS)
                new_fu     = st.selectbox("Follow-up Preference", FOLLOWUP_OPTS)
                new_cust   = st.selectbox("Customer", list(cust_map2.keys()))
            submit = st.form_submit_button("Create Order", use_container_width=True, type="primary")

        if submit:
            if not new_oid or not new_mfr:
                st.error("Order ID and Manufacturer are required.")
            else:
                result = run_query("""
                    INSERT INTO orders (
                        order_id, manufacturer_name, callback_number, source_url,
                        email_address, login_username, password,
                        customer_id, status, follow_up_preference
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (new_oid, new_mfr, new_cb, new_url, new_email,
                      new_uname, new_pwd, cust_map2.get(new_cust), new_status, new_fu), fetch=False)
                if result:
                    st.success("Order " + new_oid + " created!")
                    st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# CUSTOMERS
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "👤 Customers":
    st.markdown("<div class='sec-header'>Customers Management</div>", unsafe_allow_html=True)
    tab_view, tab_add = st.tabs(["📋 View & Edit", "➕ Add New Customer"])

    with tab_view:
        customers = run_query("SELECT * FROM customers ORDER BY created_at DESC") or []
        if not customers:
            st.info("No customers found.")
        else:
            df = pd.DataFrame(customers)[["id","name","email","phone","created_at"]]
            df.columns = ["ID","Name","Email","Phone","Created At"]
            st.dataframe(df, use_container_width=True, hide_index=True)

            st.markdown("---")
            st.markdown("#### Edit / Delete a Customer")
            cust_labels = {str(c["id"]) + "  —  " + c["name"]: c["id"] for c in customers}
            sel_label   = st.selectbox("Select Customer", list(cust_labels.keys()))
            sel_cid     = cust_labels[sel_label]
            sel_c       = next(c for c in customers if c["id"] == sel_cid)

            with st.form("edit_cust"):
                col1, col2 = st.columns(2)
                with col1:
                    c_name  = st.text_input("Name",  value=sel_c["name"])
                    c_email = st.text_input("Email", value=sel_c["email"])
                with col2:
                    c_phone = st.text_input("Phone", value=sel_c["phone"] or "")
                bc1, bc2 = st.columns(2)
                save_c   = bc1.form_submit_button("Save Changes",    use_container_width=True, type="primary")
                delete_c = bc2.form_submit_button("Delete Customer", use_container_width=True)

            if save_c:
                run_query("UPDATE customers SET name=%s, email=%s, phone=%s WHERE id=%s",
                          (c_name, c_email, c_phone, sel_cid), fetch=False)
                st.success("Customer updated!")
                st.rerun()
            if delete_c:
                run_query("DELETE FROM customers WHERE id=%s", (sel_cid,), fetch=False)
                st.success("Customer deleted.")
                st.rerun()

    with tab_add:
        st.markdown("#### Add New Customer")
        with st.form("add_customer"):
            col1, col2 = st.columns(2)
            with col1:
                nc_name  = st.text_input("Name")
                nc_email = st.text_input("Email")
            with col2:
                nc_phone = st.text_input("Phone")
            add_c = st.form_submit_button("Add Customer", use_container_width=True, type="primary")
        if add_c:
            if not nc_name or not nc_email:
                st.error("Name and Email are required.")
            else:
                run_query("INSERT INTO customers (name, email, phone) VALUES (%s,%s,%s)",
                          (nc_name, nc_email, nc_phone), fetch=False)
                st.success("Customer '" + nc_name + "' added!")
                st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# PHASES
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "🔄 Phases":
    st.markdown("<div class='sec-header'>Order Phases</div>", unsafe_allow_html=True)

    orders = run_query("SELECT order_id, manufacturer_name FROM orders ORDER BY created_at DESC") or []
    if not orders:
        st.info("No orders found.")
        st.stop()

    order_labels = {o["order_id"] + "  —  " + o["manufacturer_name"]: o["order_id"] for o in orders}
    sel_label    = st.selectbox("Select Order", list(order_labels.keys()))
    sel_oid      = order_labels[sel_label]

    phases_row = run_query("SELECT * FROM orders_phases WHERE order_id = %s", (sel_oid,))
    if not phases_row:
        st.warning("No phases record found.")
        st.stop()
    pr = phases_row[0]

    tab_view, tab_edit = st.tabs(["🗺️ Phase Timeline", "✏️ Edit Phases"])

    # ── TIMELINE VIEW ──────────────────────────────────────────────────────────
    with tab_view:
        st.markdown("#### Phase Timeline for `" + sel_oid + "`")

        for pk, plabel in PHASE_LABELS.items():
            pstatus      = pr.get(pk + "_status", "waiting")
            events       = parse_events(pr.get(pk + "_events"))
            badge_style, badge_label = PHASE_STATUS_STYLE.get(pstatus, PHASE_STATUS_STYLE["waiting"])

            # ── Phase card header ───────────────────────────────────────────
            st.markdown(
                "<div style='"
                "background:#1a1f2e;"
                "border:1px solid #2a2f42;"
                "border-radius:14px 14px 0 0;"
                "padding:16px 22px;"
                "margin-top:24px;"
                "display:flex;"
                "justify-content:space-between;"
                "align-items:center;"
                "'>"
                "<span style='"
                "font-size:.9rem;"
                "font-weight:700;"
                "color:#93c5fd;"
                "text-transform:uppercase;"
                "letter-spacing:.1em;"
                "'>" + plabel + "</span>"
                "<span style='"
                + badge_style +
                "padding:4px 16px;"
                "border-radius:20px;"
                "font-size:.72rem;"
                "font-weight:700;"
                "letter-spacing:.06em;"
                "'>" + badge_label + "</span>"
                "</div>",
                unsafe_allow_html=True,
            )

            # ── Events body ─────────────────────────────────────────────────
            if not events:
                st.markdown(
                    "<div style='"
                    "background:#141824;"
                    "border:1px solid #2a2f42;"
                    "border-top:none;"
                    "border-radius:0 0 14px 14px;"
                    "padding:16px 22px;"
                    "'>"
                    "<span style='color:#475569;font-size:.82rem;'>No events recorded.</span>"
                    "</div>",
                    unsafe_allow_html=True,
                )
            else:
                total_ev = len(events)
                for idx, ev in enumerate(events):
                    ev_status  = ev.get("status", "waiting")
                    dot_color  = EV_DOT_COLOR.get(ev_status, "#334155")
                    txt_color  = EV_TEXT_COLOR.get(ev_status, "#64748b")
                    ev_name    = ev.get("event_name", "")
                    actual     = str(ev.get("actual_date") or "—")
                    projected  = str(ev.get("projected_date") or "—")
                    is_last    = (idx == total_ev - 1)
                    bot_radius = "border-radius:0 0 14px 14px;" if is_last else ""
                    glow       = "box-shadow:0 0 8px " + dot_color + ";" if ev_status == "current" else ""

                    st.markdown(
                        "<div style='"
                        "display:flex;"
                        "align-items:center;"
                        "gap:14px;"
                        "background:#141824;"
                        "border-left:1px solid #2a2f42;"
                        "border-right:1px solid #2a2f42;"
                        "border-bottom:1px solid #2a2f42;"
                        + bot_radius +
                        "padding:11px 22px;"
                        "'>"
                        # dot
                        "<div style='"
                        "width:10px;"
                        "height:10px;"
                        "border-radius:50%;"
                        "background:" + dot_color + ";"
                        "flex-shrink:0;"
                        + glow +
                        "'></div>"
                        # event name
                        "<span style='"
                        "font-family:monospace;"
                        "font-size:.83rem;"
                        "color:" + txt_color + ";"
                        "flex:1;"
                        "font-weight:500;"
                        "'>" + ev_name + "</span>"
                        # dates
                        "<span style='"
                        "font-size:.74rem;"
                        "color:#475569;"
                        "white-space:nowrap;"
                        "'>"
                        "Actual: <b style='color:#94a3b8'>" + actual + "</b>"
                        "&nbsp;|&nbsp;"
                        "Projected: <b style='color:#94a3b8'>" + projected + "</b>"
                        "</span>"
                        "</div>",
                        unsafe_allow_html=True,
                    )

    # ── EDIT PHASES ────────────────────────────────────────────────────────────
    with tab_edit:
        st.markdown("#### Edit Phases for `" + sel_oid + "`")
        st.info("Edit phase statuses and event details, then click Save All to persist changes.")

        updated_phases = {}

        for pk, plabel in PHASE_LABELS.items():
            pstatus = pr.get(pk + "_status", "waiting")
            events  = parse_events(pr.get(pk + "_events"))
            _, badge_label = PHASE_STATUS_STYLE.get(pstatus, PHASE_STATUS_STYLE["waiting"])

            with st.expander(plabel + "  ·  " + badge_label, expanded=(pstatus == "inprogress")):
                new_status = st.selectbox(
                    "Phase Status",
                    STATUS_OPTS,
                    index=STATUS_OPTS.index(pstatus) if pstatus in STATUS_OPTS else 0,
                    key=pk + "_pstatus_" + sel_oid,
                )

                st.markdown("**Events**")
                new_events = []

                for i, ev in enumerate(events):
                    st.markdown(
                        "<small style='color:#64748b;font-weight:600;'>EVENT " + str(i + 1) + "</small>",
                        unsafe_allow_html=True,
                    )
                    ec1, ec2, ec3, ec4 = st.columns([3, 2, 2, 2])
                    ev_name   = ec1.text_input("Event Name",     value=ev.get("event_name", ""),      key=pk + "_ev_name_"   + str(i) + "_" + sel_oid)
                    ev_actual = ec2.text_input("Actual Date",    value=ev.get("actual_date") or "",   key=pk + "_ev_actual_" + str(i) + "_" + sel_oid)
                    ev_proj   = ec3.text_input("Projected Date", value=ev.get("projected_date") or "", key=pk + "_ev_proj_"  + str(i) + "_" + sel_oid)
                    cur_ev_st = ev.get("status", "waiting")
                    ev_st_idx = EV_STATUS_OPTS.index(cur_ev_st) if cur_ev_st in EV_STATUS_OPTS else 2
                    ev_status = ec4.selectbox("Status", EV_STATUS_OPTS, index=ev_st_idx, key=pk + "_ev_status_" + str(i) + "_" + sel_oid)

                    new_events.append({
                        "event_name":     ev_name,
                        "actual_date":    ev_actual or None,
                        "projected_date": ev_proj   or None,
                        "status":         ev_status,
                    })
                    st.markdown("<hr style='border-color:#1e2130;margin:4px 0;'>", unsafe_allow_html=True)

                st.markdown("**Add a New Event**")
                ae1, ae2, ae3, ae4 = st.columns([3, 2, 2, 2])
                add_name   = ae1.text_input("Event Name",     key=pk + "_add_name_"   + sel_oid)
                add_actual = ae2.text_input("Actual Date",    key=pk + "_add_actual_" + sel_oid)
                add_proj   = ae3.text_input("Projected Date", key=pk + "_add_proj_"   + sel_oid)
                add_status = ae4.selectbox("Status", EV_STATUS_OPTS, index=2, key=pk + "_add_status_" + sel_oid)

                if add_name.strip():
                    new_events.append({
                        "event_name":     add_name.strip(),
                        "actual_date":    add_actual or None,
                        "projected_date": add_proj   or None,
                        "status":         add_status,
                    })

                updated_phases[pk] = {"status": new_status, "events": new_events}

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Save All Phase Changes", use_container_width=True, type="primary"):
            run_query("""
                UPDATE orders_phases SET
                    phase_01_status=%s, phase_01_events=%s,
                    phase_02_status=%s, phase_02_events=%s,
                    phase_03_status=%s, phase_03_events=%s,
                    phase_04_status=%s, phase_04_events=%s,
                    phase_05_status=%s, phase_05_events=%s,
                    updated_at=NOW()
                WHERE order_id=%s
            """, (
                updated_phases["phase_01"]["status"], json.dumps(updated_phases["phase_01"]["events"]),
                updated_phases["phase_02"]["status"], json.dumps(updated_phases["phase_02"]["events"]),
                updated_phases["phase_03"]["status"], json.dumps(updated_phases["phase_03"]["events"]),
                updated_phases["phase_04"]["status"], json.dumps(updated_phases["phase_04"]["events"]),
                updated_phases["phase_05"]["status"], json.dumps(updated_phases["phase_05"]["events"]),
                sel_oid,
            ), fetch=False)
            st.success("All phases saved for " + sel_oid + "!")
            st.rerun()