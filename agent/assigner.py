import itertools
from agent.scorer import score_engineers
from agent.explainer import explain

ACK_WINDOW_MIN = 30      # engineer must acknowledge within this many (simulated) minutes
MAX_REASSIGNMENTS = 3    # loop guard so a ticket never bounces forever

_ids = itertools.count(1)


def new_ticket(description: str, category: str, priority: str) -> dict:
    return {
        "ticket_id": f"T{next(_ids):03d}",
        "description": description,
        "category": category,
        "priority": priority,
        "assigned_to": None,
        "assigned_name": None,
        "acknowledged": False,
        "minutes_waiting": 0,
        "tried": [],
        "reassignments": 0,
        "state": "new",       # new / assigned / acknowledged / escalated
    }


def _adjust_load(engineers, engineer_id, delta):
    idx = engineers.index[engineers["engineer_id"] == engineer_id][0]
    engineers.at[idx, "open_tickets"] = max(0, int(engineers.at[idx, "open_tickets"]) + delta)


def assign(ticket: dict, engineers, trigger: str = "") -> dict:
    """Pick the best eligible engineer. Returns an audit-log event."""
    action = "reassign" if trigger else "assign"
    table = score_engineers(engineers, ticket["category"], exclude=ticket["tried"])
    best = table.iloc[0]

    if not best["eligible"]:
        ticket.update(assigned_to=None, assigned_name=None, state="escalated")
        facts = {"action": "escalate", "category": ticket["category"], "trigger": trigger}
        return _event(ticket, "escalate", "Duty Manager", explain(facts), table)

    ticket.update(assigned_to=best["engineer_id"], assigned_name=best["name"],
                  state="assigned", acknowledged=False, minutes_waiting=0)
    ticket["tried"].append(best["engineer_id"])
    _adjust_load(engineers, best["engineer_id"], +1)

    facts = {"action": action, "category": ticket["category"], "engineer": best["name"],
             "skill_fit": best["skill_fit"], "open_tickets": int(best["open_tickets"]),
             "trigger": trigger}
    return _event(ticket, action, best["name"], explain(facts), table)


def check_and_reassign(ticket: dict, engineers):
    """The monitoring step. Returns an event if it had to act, else None."""
    if ticket["state"] != "assigned":
        return None

    row = engineers[engineers["engineer_id"] == ticket["assigned_to"]].iloc[0]
    trigger = ""
    if row["status"] != "available":
        trigger = f"{row['name']} became {row['status'].replace('_', ' ')}"
    elif ticket["minutes_waiting"] >= ACK_WINDOW_MIN and not ticket["acknowledged"]:
        trigger = f"{row['name']} did not acknowledge within {ACK_WINDOW_MIN} minutes"

    if not trigger:
        return None

    if ticket["reassignments"] >= MAX_REASSIGNMENTS:
        ticket["state"] = "escalated"
        facts = {"action": "escalate", "category": ticket["category"], "trigger": trigger}
        return _event(ticket, "escalate", "Duty Manager",
                      explain(facts) + " (reassignment limit reached)", None)

    _adjust_load(engineers, ticket["assigned_to"], -1)
    ticket["reassignments"] += 1
    return assign(ticket, engineers, trigger=trigger)


def acknowledge(ticket: dict):
    if ticket["state"] == "assigned":
        ticket["acknowledged"] = True
        ticket["state"] = "acknowledged"


def _event(ticket, action, engineer, reason, table):
    return {
        "ticket_id": ticket["ticket_id"],
        "action": action,
        "engineer": engineer,
        "reason": reason,
        "scores": table,
    }
