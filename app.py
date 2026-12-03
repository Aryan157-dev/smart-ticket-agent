import pandas as pd
import streamlit as st

from agent.classifier import classify_ticket
from agent.scorer import load_engineers
from agent.assigner import (new_ticket, assign, check_and_reassign,
                            acknowledge, ACK_WINDOW_MIN)

st.set_page_config(page_title="Smart Ticket Assignment Agent", layout="wide")

# ---------- state ----------
if "engineers" not in st.session_state:
    st.session_state.engineers = load_engineers()
    st.session_state.tickets = []
    st.session_state.log = []


def reset_demo():
    st.session_state.engineers = load_engineers()
    st.session_state.tickets = []
    st.session_state.log = []


def run_monitor():
    """The agent's watch loop: check every open ticket, act if needed."""
    for t in st.session_state.tickets:
        event = check_and_reassign(t, st.session_state.engineers)
        if event:
            st.session_state.log.insert(0, event)


# ---------- header ----------
st.title("Smart Ticket Assignment Agent")
st.caption("Assigns each ticket to the best available engineer, watches it, "
           "and reassigns automatically if conditions change. Synthetic data only.")

tickets = st.session_state.tickets
log = st.session_state.log
c1, c2, c3, c4 = st.columns(4)
c1.metric("Tickets handled", len(tickets))
c2.metric("Auto-reassignments", sum(1 for e in log if e["action"] == "reassign"))
c3.metric("Escalations to manager", sum(1 for e in log if e["action"] == "escalate"))
c4.metric("Acknowledged", sum(1 for t in tickets if t["state"] == "acknowledged"))

# ---------- sidebar: engineers ----------
with st.sidebar:
    st.header("Engineers")
    view = st.session_state.engineers.copy()
    view["skills"] = view["skills"].apply(lambda s: ", ".join(s))
    st.dataframe(view[["name", "skills", "status", "open_tickets"]],
                 hide_index=True, width="stretch")
    st.button("Reset demo", on_click=reset_demo)

# ---------- 1. submit a ticket ----------
st.subheader("1. New ticket")
samples = pd.read_csv("data/tickets.csv")["description"].tolist()
left, right = st.columns([2, 1])
with left:
    choice = st.selectbox("Pick a sample ticket or write your own below", ["(write my own)"] + samples)
    text = st.text_input("Ticket description", value="" if choice == "(write my own)" else choice)
with right:
    st.write("")
    st.write("")
    submit = st.button("Submit ticket", type="primary")

if submit and text.strip():
    with st.spinner("Agent is classifying and assigning..."):
        info = classify_ticket(text.strip())
        t = new_ticket(text.strip(), info["category"], info["priority"])
        st.session_state.tickets.append(t)
        event = assign(t, st.session_state.engineers)
        st.session_state.log.insert(0, event)
    st.rerun()

# ---------- 2. live queue ----------
st.subheader("2. Live ticket queue")
if tickets:
    q = pd.DataFrame([{
        "Ticket": t["ticket_id"], "Description": t["description"][:55],
        "Category": t["category"], "Priority": t["priority"],
        "Assigned to": t["assigned_name"] or "-", "State": t["state"],
        "Reassignments": t["reassignments"], "Minutes waiting": t["minutes_waiting"],
    } for t in reversed(tickets)])
    st.dataframe(q, hide_index=True, width="stretch")
else:
    st.info("No tickets yet. Submit one above.")

# ---------- 3. simulate changes ----------
st.subheader("3. Simulate real-world changes")
open_tickets = [t for t in tickets if t["state"] == "assigned"]
if open_tickets:
    ids = [t["ticket_id"] for t in open_tickets]
    sel_id = st.selectbox("Choose an assigned ticket", ids)
    sel = next(t for t in open_tickets if t["ticket_id"] == sel_id)
    b1, b2, b3 = st.columns(3)

    if b1.button(f"Set {sel['assigned_name']} offline"):
        idx = st.session_state.engineers.index[
            st.session_state.engineers["engineer_id"] == sel["assigned_to"]][0]
        st.session_state.engineers.at[idx, "status"] = "offline"
        run_monitor()
        st.rerun()

    if b2.button(f"Advance time +15 min (ack window {ACK_WINDOW_MIN} min)"):
        for t in st.session_state.tickets:
            if t["state"] == "assigned":
                t["minutes_waiting"] += 15
        run_monitor()
        st.rerun()

    if b3.button(f"{sel['assigned_name']} acknowledges"):
        acknowledge(sel)
        st.rerun()
else:
    st.caption("Controls appear once a ticket is assigned and waiting for acknowledgement.")

# ---------- 4. decision log ----------
st.subheader("4. Agent decision log")
if log:
    for e in log:
        icon = {"assign": "Assigned", "reassign": "Reassigned", "escalate": "Escalated"}[e["action"]]
        st.markdown(f"**{e['ticket_id']} - {icon} -> {e['engineer']}**  \n{e['reason']}")
        if e["scores"] is not None:
            with st.expander("Why this engineer? (scoring detail)"):
                st.dataframe(e["scores"][["name", "status", "skill_fit", "open_tickets",
                                          "score", "eligible", "why_not"]],
                             hide_index=True, width="stretch")
else:
    st.caption("Decisions will appear here, newest first.")
