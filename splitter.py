import db

def compute_balances(entries, participants):

    if len(participants) < 2:
        raise ValueError("Need at least 2 participants")

    paid = {p: 0.0 for p in participants}

    for who, amt in entries:

        if who not in paid or amt <= 0:
            raise ValueError("Invalid shared expense")

        paid[who] += amt

    share = sum(paid.values()) / len(participants)

    return {
        p: round(paid[p] - share, 2)
        for p in participants
    }
def get_balances_from_db(participants):
    df = db.get_shared()

    entries = [
        (row["paid_by"], float(row["amount"]))
        for _, row in df.iterrows()
    ]

    return compute_balances(entries, participants)

entries=[("A",900),("B",300)]
participants=["A","B","C"]
balances = compute_balances(entries, participants)
print(balances)

def settle(balances):
    cred = sorted(
        [[p, b] for p, b in balances.items() if b > 0.005],
        key=lambda x: -x[1]
    )

    debt = sorted(
        [[p, -b] for p, b in balances.items() if b < -0.005],
        key=lambda x: -x[1]
    )

    result = []
    i = 0
    j = 0

    while i < len(debt) and j < len(cred):
        pay = round(min(debt[i][1], cred[j][1]), 2)

        result.append((debt[i][0], cred[j][0], pay))

        debt[i][1] -= pay
        cred[j][1] -= pay

        if debt[i][1] < 0.005:
            i += 1

        if cred[j][1] < 0.005:
            j += 1

    return result

def settlements_text(settlements):
    messages = []

    for debtor, creditor, amount in settlements:
        messages.append(
            f"{debtor} pays {creditor} Rs {amount:.2f}"
        )

    return messages

settlements = settle(balances)
print(settlements)
print(settlements_text(settlements))
