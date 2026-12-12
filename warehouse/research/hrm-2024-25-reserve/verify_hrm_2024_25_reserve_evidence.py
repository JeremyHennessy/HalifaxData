"""Offline fiscal evidence fixture. No production DB or network access."""
from decimal import Decimal
import json
from pathlib import Path
import re
import sqlite3

f = json.loads(Path(__file__).with_name("hrm-2024-25-reserve-evidence.json").read_text())
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE sources(id TEXT PRIMARY KEY, url TEXT NOT NULL, locator TEXT NOT NULL);
CREATE TABLE obs(
 id TEXT PRIMARY KEY, scope TEXT NOT NULL, fy TEXT NOT NULL, measure TEXT NOT NULL,
 stage TEXT NOT NULL, value INTEGER NOT NULL, approx INTEGER NOT NULL,
 reserve TEXT, src TEXT NOT NULL REFERENCES sources(id),
 UNIQUE(scope,fy,measure,stage,src)
);
""")
db.execute("PRAGMA foreign_keys=ON")
for key,s in f["sources"].items():
    assert s["url"].startswith("https://") and s["where"] and s["authority"]
    db.execute("INSERT INTO sources VALUES(?,?,?)",(key,s["url"],s["where"]))
for row in f["rows"]:
    assert set(row) == set(f["definitions"])
    text = row["raw"]
    if text == "-":
        assert row["id"] == "after"  # statement dash, not imputed no-data
        units = Decimal(0)
    elif re.fullmatch(r"\$\d+\.\dM",text):
        assert row["approximate"] and row["scale"] == 1000000
        units = Decimal(text[1:-1])
    else:
        assert row["scale"] == 1000 and not row["approximate"]
        number = text.replace(",","")
        units = Decimal("-"+number[1:-1] if number.startswith("(") else number)
    assert units*row["scale"] == row["cad"]
    db.execute("INSERT INTO obs VALUES(?,?,?,?,?,?,?,?,?)",
               (row["id"],row["scope"],row["fiscal_year_end"],row["measure"],
                row["stage"],row["cad"],row["approximate"],row["reserve_code"],row["source_id"]))
db.commit()

def value(scope, fy, measure, stage):
    r = db.execute("SELECT value FROM obs WHERE scope=? AND fy=? AND measure=? AND stage=?",(scope,fy,measure,stage)).fetchall()
    assert len(r) <= 1
    return r[0][0] if r else None

fy="2025-03-31"
A = lambda measure: value("consolidated",fy,measure,"audited_actual")
G = lambda measure: value("general_rate",fy,measure,"reported_statement")
assert A("revenue") - A("expenses") == A("annual_surplus") == 59_838_000
assert value("consolidated",fy,"annual_surplus","budget")==8_981_000
assert G("surplus_before_transfers") + G("reserve_transfer") == G("surplus_after_transfers") == 0
assert value("general_rate",fy,"annual_surplus","audited_actual") is None
assert value("consolidated",fy,"reserve_transfer","council_authorized") is None
vs = lambda stage: value("consolidated","2024-03-31","net_financial_assets",stage)
assert vs("as_previously_reported") + vs("restatement_adjustment") == vs("restated") == 569_130_000
def named(stage):
    return db.execute("SELECT reserve,value,approx FROM obs WHERE scope='general_rate' AND fy=? AND measure='reserve_transfer' AND stage=?",(fy,stage)).fetchone()
auth, signed, approx = named("council_authorized")
assert (auth,signed,approx)==("Q416",3_500_000,1)
assert named("reported_statement")==("Q421",-3_474_000,0)
assert named("staff_discussion_recommendation")==("Q421",3_500_000,1)
assert named("posted_ledger") is None and named("paid_cash") is None
ans = dict(consolidated_actual_cad=A("annual_surplus"),
           general_rate_before_cad=G("surplus_before_transfers"),
           general_rate_after_cad=G("surplus_after_transfers"),
           authorized_reserve=auth,authorized_cad_approx=signed,
           statement_reserve=named("reported_statement")[0],
           posted_reserve=None,posted_amount_cad=None,status="authorization_verified_posting_unverified")
assert ans == f["expected"]
print(json.dumps(ans,sort_keys=True))
