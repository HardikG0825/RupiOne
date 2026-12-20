from splitter import compute_balances, settle, settlements_text

participants = ["Hari", "Rahul", "Anita", "Hardik"]

expenses = [
    ("Hari", 2000),     # Groceries
    ("Rahul", 800),     # Wi-Fi
    ("Anita", 1200),    # Electricity
    ("Hardik", 600),    # Gas
    ("Hari", 400),      # Cleaning
]

balances = compute_balances(expenses, participants)

print("\n===== EXPENSE SUMMARY =====")

for person, balance in balances.items():
    if balance > 0:
        print(f"{person} should receive Rs {balance:.2f}")
    elif balance < 0:
        print(f"{person} owes Rs {abs(balance):.2f}")
    else:
        print(f"{person} is settled")

transactions = settle(balances)

print("\n===== SETTLEMENTS =====")

for message in settlements_text(transactions):
    print(message)