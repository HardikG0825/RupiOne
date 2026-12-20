"""Equal expense splitter and minimal settlement calculator."""

import db


def _clean_participants(participants):
    """Validate and normalize participant names."""
    if participants is None:
        raise ValueError("Participants cannot be None")

    cleaned = [str(p).strip() for p in participants if str(p).strip()]

    if len(cleaned) != len(set(cleaned)):
        raise ValueError("Duplicate participant names are not allowed")

    if len(cleaned) < 2:
        raise ValueError("Need at least 2 participants")

    return cleaned


def compute_balances(entries, participants):
    """Compute net balances (positive = is owed, negative = owes)."""
    people = _clean_participants(participants)
    paid = {p: 0.0 for p in people}

    for who, amt in entries:
        payer = str(who).strip()

        try:
            amount = float(amt)
        except (TypeError, ValueError):
            raise ValueError(f"Invalid shared expense amount: {amt}")

        if amount != amount or amount in (float("inf"), float("-inf")) or amount <= 0:
            raise ValueError(f"Invalid shared expense amount: {amt}")

        if payer not in paid:
            raise ValueError(
                f"Invalid shared expense: '{payer}' is not in participants"
            )

        paid[payer] += amount

    share = sum(paid.values()) / len(people)

    balances = {
        person: round(paid[person] - share, 2)
        for person in people
    }

    # Correct rounding differences so balances sum to zero.
    difference = round(sum(balances.values()), 2)

    if difference != 0:
        balances[people[-1]] = round(
            balances[people[-1]] - difference, 2
        )

    return balances


def get_balances_from_db(participants, user=None):
    """Load shared expenses from database and compute balances."""
    df = db.get_shared(user=user)

    entries = [
        (row["paid_by"], float(row["amount"]))
        for _, row in df.iterrows()
    ]

    return compute_balances(entries, participants)


def settle(balances):
    """Return minimal list of (payer, receiver, amount) transfers."""
    cred = sorted(
        [[p, b] for p, b in balances.items() if b > 0.005],
        key=lambda x: -x[1],
    )

    debt = sorted(
        [[p, -b] for p, b in balances.items() if b < -0.005],
        key=lambda x: -x[1],
    )

    result = []
    i = 0
    j = 0

    while i < len(debt) and j < len(cred):
        pay = round(min(debt[i][1], cred[j][1]), 2)

        if pay <= 0.005:
            break

        result.append((debt[i][0], cred[j][0], pay))

        debt[i][1] = round(debt[i][1] - pay, 2)
        cred[j][1] = round(cred[j][1] - pay, 2)

        if debt[i][1] <= 0.005:
            i += 1

        if cred[j][1] <= 0.005:
            j += 1

    return result


def settlements_text(settlements):
    """Format settlements as human-readable lines."""
    return [
        f"{debtor} pays {creditor} Rs {amount:.2f}"
        for debtor, creditor, amount in settlements
    ]


if __name__ == "__main__":
    demo_entries = [("A", 900), ("B", 300)]
    demo_people = ["A", "B", "C"]
    demo_balances = compute_balances(demo_entries, demo_people)

    print("Balances:", demo_balances)

    demo_settlements = settle(demo_balances)
    print("Settlements:", demo_settlements)
    print("Text:", settlements_text(demo_settlements))
