from agent.llm_client import ask_llm

SYSTEM_PROMPT = (
    "You write one short, clear sentence (max 35 words) explaining an IT ticket "
    "assignment decision to a service desk lead. Use only the facts given. "
    "No greetings, no markdown."
)


def _template(facts: dict) -> str:
    if facts["action"] == "escalate":
        return (f"No eligible engineer was available for this {facts['category']} ticket, "
                f"so it was escalated to the duty manager.")
    base = (f"Assigned to {facts['engineer']} for this {facts['category']} ticket: "
            f"skill fit {facts['skill_fit']}, {facts['open_tickets']} open tickets, currently available.")
    if facts["action"] == "reassign":
        base = f"Reassigned because {facts['trigger']}. " + base
    return base


def explain(facts: dict) -> str:
    """facts: action, category, engineer, skill_fit, open_tickets, trigger."""
    try:
        text = ask_llm(SYSTEM_PROMPT, str(facts)).strip()
        return text or _template(facts)
    except Exception:
        return _template(facts)
