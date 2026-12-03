import pandas as pd
from agent.classifier import classify_ticket

tickets = pd.read_csv("data/tickets.csv")
for _, row in tickets.iterrows():
    result = classify_ticket(row["description"])
    print(row["ticket_id"], "|", result["category"], "|", result["priority"], "|", row["description"][:50])