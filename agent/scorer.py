import pandas as pd

MAX_LOAD = 8                      # an engineer at/over this many open tickets is "full"
W_SKILL, W_CAPACITY = 0.6, 0.4    # weights in the final score
RELATED = {"VPN": ["Network"], "Network": ["VPN"]}   # partial skill credit


def load_engineers(path: str = "data/engineers.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    df["skills"] = df["skills"].apply(lambda s: [x.strip() for x in str(s).split(";")])
    return df


def score_engineers(engineers: pd.DataFrame, category: str, exclude=()) -> pd.DataFrame:
    """Score every engineer for a ticket category. Returns a table, best first."""
    rows = []
    for _, e in engineers.iterrows():
        if category in e["skills"]:
            skill_score = 1.0
        elif any(r in e["skills"] for r in RELATED.get(category, [])):
            skill_score = 0.5
        else:
            skill_score = 0.0

        capacity_score = max(0.0, 1 - e["open_tickets"] / MAX_LOAD)

        blockers = []
        if e["status"] != "available":
            blockers.append(f"status is {e['status'].replace('_', ' ')}")
        if skill_score == 0:
            blockers.append("no matching skill")
        if e["open_tickets"] >= MAX_LOAD:
            blockers.append("at workload limit")
        if e["engineer_id"] in exclude:
            blockers.append("already tried for this ticket")

        score = round(100 * (W_SKILL * skill_score + W_CAPACITY * capacity_score), 1)
        rows.append({
            "engineer_id": e["engineer_id"],
            "name": e["name"],
            "skill_fit": skill_score,
            "open_tickets": int(e["open_tickets"]),
            "status": e["status"],
            "score": score,
            "eligible": len(blockers) == 0,
            "why_not": "; ".join(blockers),
        })
    table = pd.DataFrame(rows)
    return table.sort_values(["eligible", "score"], ascending=[False, False]).reset_index(drop=True)
