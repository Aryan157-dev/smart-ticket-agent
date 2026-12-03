import json
from agent.llm_client import ask_llm

CATEGORIES = ["Network", "VPN", "Access", "Email", "Software", "Hardware"]

SYSTEM_PROMPT = f"""You are an IT service desk triage agent.
Read the ticket and return ONLY a JSON object with:
  "category": one of {CATEGORIES}
  "priority": one of ["Low", "Medium", "High"]
  "reason": a short phrase on why you chose that category

Priority guide: High = many users affected, outage, or work fully blocked.
Medium = one user partly blocked. Low = minor inconvenience or a request.

Examples:
Ticket: "VPN drops every 10 minutes" -> {{"category": "VPN", "priority": "Medium", "reason": "remote access connection issue"}}
Ticket: "Account locked after wrong password" -> {{"category": "Access", "priority": "Medium", "reason": "login/account lockout"}}
Ticket: "Whole floor has no internet" -> {{"category": "Network", "priority": "High", "reason": "outage affecting many users"}}
Ticket: "Need a second monitor" -> {{"category": "Hardware", "priority": "Low", "reason": "equipment request"}}
"""

# Safety net so the demo never crashes if the LLM call fails.
KEYWORDS = {
    "VPN": ["vpn"],
    "Network": ["wifi", "network", "internet", "slow"],
    "Access": ["password", "locked", "access", "permission", "login"],
    "Email": ["outlook", "email", "mail"],
    "Software": ["install", "software", "app", "application"],
    "Hardware": ["laptop", "screen", "printer", "keyboard", "mouse", "monitor"],
}


def _fallback(text: str) -> dict:
    t = text.lower()
    for cat, words in KEYWORDS.items():
        if any(w in t for w in words):
            return {"category": cat, "priority": "Medium",
                    "reason": "keyword match (LLM unavailable)"}
    return {"category": "Software", "priority": "Medium",
            "reason": "default (LLM unavailable)"}


def classify_ticket(description: str) -> dict:
    try:
        raw = ask_llm(SYSTEM_PROMPT, f'Ticket: "{description}"', json_mode=True)
        result = json.loads(raw)
        if result.get("category") not in CATEGORIES:
            return _fallback(description)
        result.setdefault("priority", "Medium")
        result.setdefault("reason", "")
        return result
    except Exception:
        return _fallback(description)
