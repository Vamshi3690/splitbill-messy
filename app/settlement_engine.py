from app.currency_utils import from_cents, to_cents


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        total_cents = to_cents(expense["amount"])
        participants = expense["participants"] or list(members)
        balances[expense["payer"]] += total_cents

        total_rupees, extra_cents = divmod(total_cents, 100)
        if extra_cents == 0:
            base_rupees, leftover_rupees = divmod(total_rupees, len(participants))
            for index, person in enumerate(participants):
                share_cents = (base_rupees + (1 if index < leftover_rupees else 0)) * 100
                balances[person] -= share_cents
        else:
            base_cents, leftover_cents = divmod(total_cents, len(participants))
            for index, person in enumerate(participants):
                share_cents = base_cents + (1 if index < leftover_cents else 0)
                balances[person] -= share_cents
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = [(-balances[name], name) for name in members if balances[name] < 0]
    creditors = [(balances[name], name) for name in members if balances[name] > 0]

    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = min(owed, due)
        transfers.append({"from": debtor, "to": creditor, "amount": from_cents(paid)})

        owed -= paid
        due -= paid
        debtors[i] = (owed, debtor)
        creditors[j] = (due, creditor)
        if owed == 0:
            i += 1
        if due == 0:
            j += 1
    return transfers
