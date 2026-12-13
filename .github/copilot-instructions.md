# SplitBill change rules

- Store and return amounts as rupee strings with exactly two decimal places, such as `"100.00"`.
- Split expenses equally across participants in listed order by whole rupees, assigning each leftover rupee to the earliest remaining participant name.
- Credit the payer with the full expense amount, then subtract the payer's own share like every other participant.
- `POST /groups` must return status `201` with `{id, name, participants}`.
- `POST /groups/{id}/expenses` must return status `201` for valid expenses.
- Omitted expense participants must mean the entire group in the group's stored order.
- `GET /groups/{id}/settlement` must return `{transfers: [{from, to, amount}]}`.
- Missing groups must return status `404`.
- Bad amounts, unknown people, and empty names must return status `400` or `422`, never `500`.
- Store names exactly as given, including apostrophes such as `O'Brien`.
- Blank group names and blank participant names must return status `400` or `422`.
- A payer who is not in the group must return status `400` or `422`.
- Paying only for yourself must create no transfer.
