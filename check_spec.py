"""Throwaway spec-compliance probe (not part of the project)."""
import os
import tempfile

from fastapi.testclient import TestClient

from app.main import create_app

handle = tempfile.NamedTemporaryFile(prefix="speccheck-", suffix=".db", delete=False)
handle.close()
os.environ["SPLITBILL_DB"] = handle.name
client = TestClient(create_app())

results = []


def check(label, got, want):
    ok = got == want
    results.append((ok, label, got, want))


# 1. The core example: Asha pays 100 for Dev, Rhea, Asha
r = client.post("/groups", json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]})
gid = r.json()["id"]
check("POST /groups -> 201", r.status_code, 201)
check("group payload shape", sorted(r.json().keys()), ["id", "name", "participants"])

r = client.post(f"/groups/{gid}/expenses",
                json={"payer": "Asha", "amount": "100.00", "description": "dinner",
                      "participants": ["Dev", "Rhea", "Asha"]})
check("POST expense -> 201", r.status_code, 201)

t = client.get(f"/groups/{gid}/settlement").json()["transfers"]
check("spec example transfers", t, [
    {"from": "Dev", "to": "Asha", "amount": "34.00"},
    {"from": "Rhea", "to": "Asha", "amount": "33.00"},
])

# 2. Missing group -> 404
check("GET missing group -> 404", client.get("/groups/999999").status_code, 404)
check("GET missing settlement -> 404", client.get("/groups/999999/settlement").status_code, 404)
check("POST expense missing group -> 404",
      client.post("/groups/999999/expenses",
                  json={"payer": "A", "amount": "10.00"}).status_code, 404)

# 3. Bad amount -> 400/422, never 500
for bad in ["abc", "", "-5.00", "0.00", None, 100, "100", "100.5"]:
    code = client.post(f"/groups/{gid}/expenses",
                       json={"payer": "Asha", "amount": bad, "description": "x"}).status_code
    check(f"bad amount {bad!r} -> 400/422", code in (400, 422), True)

# 4. Payer not in group -> 400/422
code = client.post(f"/groups/{gid}/expenses",
                   json={"payer": "Zoe", "amount": "10.00", "description": "x"}).status_code
check("unknown payer -> 400/422", code in (400, 422), True)

# 5. Participant not in group -> 400/422
code = client.post(f"/groups/{gid}/expenses",
                   json={"payer": "Asha", "amount": "10.00", "description": "x",
                         "participants": ["Dev", "Zoe"]}).status_code
check("unknown participant -> 400/422", code in (400, 422), True)

# 6. Blank group name / blank participant -> 400/422
code = client.post("/groups", json={"name": "   ", "participants": ["A"]}).status_code
check("blank group name -> 400/422", code in (400, 422), True)
code = client.post("/groups", json={"name": "G", "participants": ["A", "  "]}).status_code
check("blank participant -> 400/422", code in (400, 422), True)

# 7. O'Brien survives storage, round trip
r = client.post("/groups", json={"name": "Pub", "participants": ["O'Brien", "Sam"]})
check("O'Brien group -> 201", r.status_code, 201)
check("O'Brien stored as given", r.json()["participants"], ["O'Brien", "Sam"])

# 8. Omitted participants = whole group, group order
r = client.post("/groups", json={"name": "G2", "participants": ["Dev", "Rhea", "Asha"]})
gid2 = r.json()["id"]
client.post(f"/groups/{gid2}/expenses",
            json={"payer": "Asha", "amount": "100.00", "description": "dinner"})
t = client.get(f"/groups/{gid2}/settlement").json()["transfers"]
check("omitted participants uses whole group", t, [
    {"from": "Dev", "to": "Asha", "amount": "34.00"},
    {"from": "Rhea", "to": "Asha", "amount": "33.00"},
])

# 9. Paying only for yourself -> no transfer
r = client.post("/groups", json={"name": "G3", "participants": ["Asha", "Dev"]})
gid3 = r.json()["id"]
client.post(f"/groups/{gid3}/expenses",
            json={"payer": "Asha", "amount": "40.00", "description": "self",
                  "participants": ["Asha"]})
check("self-only payment -> no transfers",
      client.get(f"/groups/{gid3}/settlement").json()["transfers"], [])

# 10. No stray 500s anywhere
codes = set()
for body in [{"payer": "Asha", "amount": "x"}, {"payer": "Asha", "amount": "10.00", "participants": []},
             {"amount": "10.00"}, {}, {"payer": "", "amount": "10.00"}]:
    codes.add(client.post(f"/groups/{gid}/expenses", json=body).status_code)
codes.add(client.post("/groups", json={}).status_code)
codes.add(client.post("/groups", json={"name": "x", "participants": "notalist"}).status_code)
check("no 500s on bad input", 500 in codes, False)

failed = [r for r in results if not r[0]]
for ok, label, got, want in results:
    print(f"{'PASS' if ok else 'FAIL'}  {label}" + ("" if ok else f"  got={got!r} want={want!r}"))
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
