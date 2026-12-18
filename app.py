import os
import json
import sqlite3
from datetime import datetime
from typing import Annotated, Literal
import streamlit as st
from pydantic import BaseModel, StringConstraints, ValidationError

# ---------------------------------------------------------
# 1. Page Configuration & Custom CSS Styling
# ---------------------------------------------------------
st.set_page_config(
    page_title="Student Support Assistant",
    page_icon="🎓",
    layout="centered",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .hero-box {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        padding: 1.6rem 2rem;
        border-radius: 14px;
        color: #ffffff;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.12);
    }
    .hero-box h1 {
        color: #ffffff !important;
        font-size: 1.85rem;
        margin: 0 0 0.35rem 0;
        font-weight: 700;
    }
    .hero-box p {
        color: #cbd5e1 !important;
        font-size: 0.95rem;
        margin: 0;
    }
    .ticket-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1.1rem 1.4rem;
        margin-bottom: 0.9rem;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }
    .ticket-meta {
        font-size: 0.8rem;
        color: #64748b;
        margin-bottom: 0.4rem;
    }
    .ticket-query {
        font-size: 0.98rem;
        color: #1e293b;
        font-weight: 600;
        margin-bottom: 0.65rem;
    }
    .badge {
        display: inline-block;
        padding: 0.22rem 0.75rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        color: #ffffff;
        letter-spacing: 0.3px;
        margin-right: 0.6rem;
    }
    .badge-IT { background-color: #2563eb; }
    .badge-Fees { background-color: #d97706; }
    .badge-General { background-color: #059669; }
    .ticket-reply {
        font-size: 0.95rem;
        color: #334155;
        vertical-align: middle;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. SQLite Database Functions
# ---------------------------------------------------------
DB_FILE = "tickets.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT,
            query TEXT,
            category TEXT,
            reply TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_ticket(query: str, category: str, reply: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    now = datetime.now().strftime("%I:%M %p")
    c.execute(
        "INSERT INTO tickets (time, query, category, reply) VALUES (?, ?, ?, ?)",
        (now, query, category, reply)
    )
    conn.commit()
    conn.close()

def load_tickets():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT time, query, category, reply FROM tickets ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return [
        {"time": r[0], "query": r[1], "category": r[2], "reply": r[3]}
        for r in rows
    ]

def clear_tickets():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM tickets")
    conn.commit()
    conn.close()

# App start hotay hi database ready karein
init_db()

# ---------------------------------------------------------
# 3. Pydantic Schemas & Model Service
# ---------------------------------------------------------
class TicketRequest(BaseModel):
    message: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=3, max_length=500)]

class TicketResponse(BaseModel):
    category: Literal["IT", "Fees", "General"]
    reply: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=1, max_length=300)]

class ProviderError(Exception):
    pass

os.environ["LLM_MODE"] = "mock"

def build_prompt(message: str) -> list[dict]:
    system_prompt = (
        "You are a student support assistant. Classify the student's request into "
        "one of three categories: 'IT', 'Fees', or 'General', and suggest a brief next step. "
        "Respond ONLY with valid JSON containing 'category' and 'reply' keys. "
        "Do not invent university policies, request passwords, or promise specific actions."
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message}
    ]

def model_service(messages: list[dict], simulate_outage: bool = False) -> str:
    if simulate_outage:
        raise ProviderError("Simulated provider outage.")
    text = messages[-1]["content"].lower()
    if any(w in text for w in ("portal", "login", "password")):
        category, reply = "IT", "Contact the IT support team."
    elif any(w in text for w in ("fee", "payment", "invoice")):
        category, reply = "Fees", "Contact the accounts office."
    else:
        category, reply = "General", "Contact the student help desk."
    return json.dumps({"category": category, "reply": reply})

def process_ticket(raw_message: str, simulate_outage: bool = False) -> TicketResponse:
    req = TicketRequest(message=raw_message)
    messages = build_prompt(req.message)
    raw_output = model_service(messages, simulate_outage=simulate_outage)
    return TicketResponse.model_validate_json(raw_output)

# ---------------------------------------------------------
# 4. Load History from SQLite & Draft Input State
# ---------------------------------------------------------
if "draft_input" not in st.session_state:
    st.session_state.draft_input = ""

history = load_tickets()

# ---------------------------------------------------------
# 5. Sidebar Controls & Live Analytics
# ---------------------------------------------------------
with st.sidebar:
    st.header("⚙️ System Controls")
    outage_mode = st.toggle("Simulate Service Outage (503)", value=False)
    if outage_mode:
        st.warning("Outage simulation active. Submissions will fail gracefully.")
    else:
        st.success("Provider Status: Online (Mock Mode)")

    st.divider()
    st.subheader("📊 Session Summary")
    total = len(history)
    it_count = sum(1 for x in history if x["category"] == "IT")
    fees_count = sum(1 for x in history if x["category"] == "Fees")
    gen_count = sum(1 for x in history if x["category"] == "General")

    c1, c2 = st.columns(2)
    c1.metric("Total Tickets", total)
    c2.metric("IT", it_count)
    c3, c4 = st.columns(2)
    c3.metric("Fees", fees_count)
    c4.metric("General", gen_count)

    st.divider()
    st.caption("Built with Pydantic v2, SQLite & Streamlit • Deterministic Mock LLM Pipeline")

# ---------------------------------------------------------
# 6. Main Interface
# ---------------------------------------------------------
st.markdown("""
<div class="hero-box">
    <h1>🎓 Student Support Assistant</h1>
    <p>Automatically classify student inquiries into <b>IT</b>, <b>Fees</b>, or <b>General</b> support and get an instant recommended next step.</p>
</div>
""", unsafe_allow_html=True)

st.markdown("**Quick Sample Queries:**")
b1, b2, b3 = st.columns(3)
if b1.button("💻 Sample: IT", use_container_width=True):
    st.session_state.draft_input = "Cannot login to portal"
if b2.button("💳 Sample: Fees", use_container_width=True):
    st.session_state.draft_input = "Where can I pay my fees?"
if b3.button("🏛️ Sample: General", use_container_width=True):
    st.session_state.draft_input = "Where is the library?"

with st.form("support_form", clear_on_submit=False):
    user_query = st.text_area(
        "Describe your request (3–500 characters):",
        value=st.session_state.draft_input,
        height=100,
        placeholder="e.g., I forgot my student portal password..."
    )
    col_sub, col_clr, _ = st.columns([1.4, 1.4, 3])
    submitted = col_sub.form_submit_button("Submit Request", type="primary", use_container_width=True)
    cleared = col_clr.form_submit_button("Clear History", use_container_width=True)

if cleared:
    clear_tickets()
    st.session_state.draft_input = ""
    st.rerun()

if submitted:
    st.session_state.draft_input = user_query
    try:
        result = process_ticket(user_query, simulate_outage=outage_mode)
        save_ticket(user_query.strip(), result.category, result.reply)
        st.rerun()
    except ValidationError:
        st.warning("⚠️ Please enter between 3 and 500 non-blank characters.")
    except ProviderError:
        st.error("🚨 Request failed: Model service is temporarily unavailable. Please try again later.")

# ---------------------------------------------------------
# 7. Ticket History Feed
# ---------------------------------------------------------
st.markdown("### Recent Support Requests")
if not history:
    st.info("No requests submitted yet. Choose a sample above or type your own question.")
else:
    for item in history:
        cat = item["category"]
        st.markdown(f"""
        <div class="ticket-card">
            <div class="ticket-meta">Submitted at {item['time']}</div>
            <div class="ticket-query">{item['query']}</div>
            <div>
                <span class="badge badge-{cat}">{cat}</span>
                <span class="ticket-reply">{item['reply']}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
