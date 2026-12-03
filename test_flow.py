from agent.classifier import classify_ticket
from agent.scorer import load_engineers
from agent.assigner import new_ticket, assign, check_and_reassign, acknowledge

eng = load_engineers()
info = classify_ticket("VPN keeps disconnecting every few minutes when I work from home")
t = new_ticket("VPN issue", info["category"], info["priority"])
e1 = assign(t, eng)
print("1.", e1["engineer"], "|", e1["reason"])

# engineer goes offline -> agent must notice and reassign
idx = eng.index[eng["engineer_id"] == t["assigned_to"]][0]
eng.at[idx, "status"] = "offline"
e2 = check_and_reassign(t, eng)
print("2.", e2["action"], "->", e2["engineer"], "|", e2["reason"])

# no acknowledgement for 30 min -> reassign again
t["minutes_waiting"] = 30
e3 = check_and_reassign(t, eng)
print("3.", e3["action"], "->", e3["engineer"], "|", e3["reason"])

# acknowledge stops further reassignment
acknowledge(t)
print("4.", check_and_reassign(t, eng), t["state"])

# nobody eligible -> escalate
t2 = new_ticket("Mainframe", "Hardware", "High")
eng["status"] = "offline"
print("5.", assign(t2, eng)["action"])
