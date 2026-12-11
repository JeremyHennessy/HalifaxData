"""Build an offline, reproducible SQLite warehouse from retained public projections.
No network, source activation, private raw publication, or Sites API calls.
Run from the repository checkout: python3 warehouse/tools/build_warehouse.py OUTPUT_DIR
"""
from __future__ import annotations
import csv
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INTAKE = ROOT / "warehouse/intake"
BASE = "ed41368e26ba22c882eb54a2a36cedcee0e1beea"
def need(ok, msg):
    if not ok:
        raise ValueError(msg)
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
def load(path, expected=None):
    raw = path.read_bytes()
    h = digest(raw)
    need(expected is None or expected == h, f"Hash mismatch: {path.name}")
    return json.loads(raw), raw, h
def ident(s):
    need(isinstance(s, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", s), f"Unsafe identifier: {s!r}")
    return '"' + s + '"'
def convert(v):
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return v
def import_table(db, name, fields, rows, *, append=False):
    cols = [f["name"] for f in fields]
    need(len({x.lower() for x in cols}) == len(cols), f"Duplicate columns {name}")
    need(all(len(r) == len(cols) for r in rows), f"Record width {name}")
    need(all(isinstance(r[0], str) and r[0] for r in rows), f"Missing primary key {name}")
    if not append:
        types = {"integer": "INTEGER", "number": "REAL", "boolean": "INTEGER"}
        ddl = ", ".join(ident(f["name"]) + " " + types.get(f.get("type"), "TEXT")
                        + (" PRIMARY KEY NOT NULL" if i == 0 else "")
                        for i, f in enumerate(fields))
        db.execute(f"CREATE TABLE {ident(name)} ({ddl})")
        db.executemany("INSERT INTO normalized_field_dictionary VALUES(?,?,?,?,?)",
            [(name, f["name"], f.get("source", f["name"]), f.get("type", "text"), f["definition"]) for f in fields])
    else:
        actual = [r[1] for r in db.execute(f"PRAGMA table_info({ident(name)})")]
        need(actual == cols, f"Append schema mismatch {name}")
    query = f"INSERT INTO {ident(name)} VALUES ({','.join('?' for _ in cols)})"
    db.executemany(query, [tuple(convert(x) for x in r) for r in rows])
def nrows(db, name):
    return db.execute(f"SELECT count(*) FROM {ident(name)}").fetchone()[0]
def csv_rows(path, expected, columns):
    raw = path.read_bytes()
    need(digest(raw) == expected, f"CSV hash mismatch {path.name}")
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        need(next(reader) == columns, f"CSV header mismatch {path.name}")
        rows = list(reader)
    need(all(len(r) == len(columns) for r in rows), f"CSV record width {path.name}")
    return rows
def build(outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    final = outdir / "nova-scotia-warehouse.sqlite"
    tmp = outdir / "nova-scotia-warehouse.sqlite.partial"
    need(not final.exists() and not tmp.exists(), "Refusing to overwrite warehouse")
    counts = {}
    source_receipts = []
    proc = INTAKE / "procurement"
    finance = INTAKE / "financial"
    try:
        db = sqlite3.connect(tmp)
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript((INTAKE / "bootstrap-sqlite-v1.sql").read_text(encoding="utf-8"))
        need(nrows(db, "fiscal_facts") == 29 and nrows(db, "source_registry") == 143
             and nrows(db, "evidence_records") == 29 and nrows(db, "collection_registry") == 26
             and nrows(db, "observed_field_profiles") == 2038
             and nrows(db, "fiscal_field_dictionary") == 22 and nrows(db, "fiscal_metric_dictionary") == 17, "Bootstrap counts")
        vals = dict(db.execute("SELECT fact_id,value_cad FROM fiscal_facts"))
        need(vals["finance-019"] - vals["finance-020"] == vals["finance-021"], "Fiscal balance")
        need(vals["finance-009"] - vals["finance-002"] == 53592000, "Budget amendment")
        db.execute("CREATE TABLE retained_collection_documents(path TEXT PRIMARY KEY,sha256 TEXT NOT NULL,bytes INTEGER NOT NULL,payload BLOB NOT NULL)")
        coverage, _, _ = load(ROOT / "data/collection-coverage.json")
        need(len(coverage["collections"]) == 26, "Coverage collection count")
        for c in coverage["collections"]:
            _, raw, h = load(ROOT / c["dataPath"], c["dataSha256"])
            db.execute("INSERT INTO retained_collection_documents VALUES (?,?,?,?)",
                       (c["dataPath"], h, len(raw), raw))
            source_receipts.append({"collection": c["id"], "path": c["dataPath"], "sha256": h, "bytes": len(raw)})
        # Compare ALL procurement CSV values against the exact retained source rows.
        idx, _, _ = load(ROOT / "data/tenders/tender-index.json")
        observed = {}
        for shard in idx["shards"]:
            p = ROOT / "data/tenders" / shard["path"]
            data, raw, h = load(p, shard["sha256"])
            need(len(raw) == shard["bytes"] and len(data["records"]) == shard["records"], "Shard size/count")
            db.execute("INSERT INTO retained_collection_documents VALUES(?,?,?,?)",
                       ("data/tenders/" + shard["path"], h, len(raw), raw))
            for r in data["records"]:
                need(r["id"] not in observed, "Duplicate source observation")
                observed[r["id"]] = [r["id"], r["sourceRowId"], r["tenderId"], r["publisherEntityLabel"],
                  r["dateFields"]["awarded_date"], r["dateFields"]["tender_close_date"],
                  r["dateFields"]["tender_start_date"], r["reportedAmount"],
                  r["categories"]["construction"], r["categories"]["goods"], r["categories"]["service"]]
        need(len(observed) == idx["recordCount"] == 33670 and len(idx["shards"]) == 34, "Tender total")
        receipt, _, _ = load(proc / "global-readback-receipt.json")
        dictionary, _, _ = load(proc / "data-dictionary.json")
        tcols = list(dictionary["tenderFields"])
        need(len(tcols) == 11, "Procurement dictionary")
        db.execute("CREATE TABLE tender_observations(" + ", ".join(ident(c) + " TEXT NOT NULL" for c in tcols)
                   + ", PRIMARY KEY(observation_id), UNIQUE(source_row_id), UNIQUE(observation_id,source_row_id))")
        db.execute("CREATE TABLE supplier_associations(observation_id TEXT NOT NULL,source_row_id TEXT NOT NULL,supplier_label TEXT NOT NULL,PRIMARY KEY(observation_id,source_row_id,supplier_label),FOREIGN KEY(observation_id,source_row_id) REFERENCES tender_observations(observation_id,source_row_id))")
        db.execute("CREATE TABLE normalized_field_dictionary(table_name TEXT,field_name TEXT,source_path TEXT,field_type TEXT,definition TEXT NOT NULL,PRIMARY KEY(table_name,field_name))")
        for table_name, fields in (("tender_observations", dictionary["tenderFields"]), ("supplier_associations", dictionary["supplierFields"])):
            db.executemany("INSERT INTO normalized_field_dictionary VALUES(?,?,?,?,?)",
                [(table_name, name, d["source"], d["type"], d["meaning"]) for name,d in fields.items()])
        seen = set()
        for f in receipt["normalizedFiles"]:
            rows = csv_rows(proc / f["file"], f["sha256"], tcols)
            need(len(rows) == f["rows"], "Normalized tender count")
            for r in rows:
                need(r[0] not in seen and observed.get(r[0]) == r, "Normalized tender value mismatch")
                seen.add(r[0])
            db.executemany("INSERT INTO tender_observations VALUES(?,?,?,?,?,?,?,?,?,?,?)",rows)
        need(seen == set(observed), "Tender normalization completeness")
        supplier_rows = csv_rows(proc / "supplier-associations.csv", receipt["supplierCSV"]["sha256"],
                                 ["observation_id","source_row_id","supplier_label"])
        sup,_,_ = load(ROOT/"data/suppliers/labels.json",receipt["supplierSourceSha256"])
        expected = [[r["observationId"],r["sourceRowId"],r["supplierLabel"]] for r in sup["records"]]
        need(supplier_rows == expected and len(supplier_rows) == 4658, "Supplier source comparison")
        db.executemany("INSERT INTO supplier_associations VALUES(?,?,?)",supplier_rows)
        # Import exact versioned financial and municipal packages.
        for name, pin in [
            ("financial-tables-v2.json","a239baa44c9bb5a09910a3a0982c77d65b0bede1b34cc0122c700139135c82dc"),
            ("capital-physician-audit-v1.json","74ec86364a743d77b993079fc152292bee3130ff94ae38c325702583b5377e68")]:
            pack,_,_ = load(finance/name,pin)
            need(pack["baseCommit"] == BASE, "Pack source commit")
            for table_name,t in pack["tables"].items():
                import_table(db,table_name,t["fields"],t["rows"])
                need(nrows(db,table_name)==len(t["rows"]), "Financial imported count")
            db.execute("INSERT INTO warehouse_metadata VALUES(?,?)", ("package:"+name,pin))
        municipal_pins = [
           "548c4748dcbf584ab4075ba0515662ae1aaa5aabe4d52bb6e57dda70070cb5fa",
           "b572c506dbb216d1012b9b3c0107c6f5c32cc3a87df09d8681e76d65110b82a2",
           "68b12106bd910b5eb49d53af60cfce2c2c5d2276d744e8ab8d624b63828f8b6f"]
        for i, pin in enumerate(municipal_pins):
            pack,_,_ = load(finance/f"municipal-operating-{i:02d}.json",pin)
            need(pack["baseCommit"] == BASE, "Municipal source commit")
            import_table(db,"municipal_operating_observations",pack["fields"],pack["rows"],append=i>0)
        expected_counts = {"fiscal_facts":29,"tender_observations":33670,"supplier_associations":4658,
            "budget_cells":219,"federal_transfer_cells":358,"appropriation_orders":2,"appropriation_clauses":23,
            "health_expense_cells":78,"municipal_operating_observations":555,"municipal_capital_rows":52,
            "municipal_capital_cells":468,"physician_payment_categories":435,"provincial_audit_status":22,
            "retained_collection_documents":60}
        for t,n in expected_counts.items():
            counts[t]=nrows(db,t)
            need(counts[t]==n, f"Count mismatch {t}")
        need(db.execute("SELECT count(*) FROM appropriation_clauses c LEFT JOIN appropriation_orders o ON c.order_id=o.order_id WHERE o.order_id IS NULL").fetchone()[0]==0,"Order relationships")
        need(db.execute("SELECT count(*) FROM municipal_capital_cells c LEFT JOIN municipal_capital_rows r ON c.rowId=r.id WHERE r.id IS NULL").fetchone()[0]==0,"Capital relationships")
        need(db.execute("SELECT count(*) FROM (SELECT municipalityLabel,municipalityType,fiscalYearLabel FROM municipal_operating_observations GROUP BY 1,2,3)").fetchone()[0]==555,"Municipal grain")
        counts["normalized_field_dictionary"]=nrows(db,"normalized_field_dictionary")
        need(not db.execute("PRAGMA foreign_key_check").fetchall(), "Foreign key check")
        need(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok", "Database integrity")
        db.commit()
        db.close()
        tmp.rename(final)
        verify=sqlite3.connect(f"file:{final}?mode=ro",uri=True)
        need(verify.execute("PRAGMA integrity_check").fetchone()[0]=="ok","Read-only reopen integrity")
        need(all(nrows(verify,t)==n for t,n in counts.items()),"Read-only reopen counts")
        verify.close()
        h=digest(final.read_bytes())
        summary={"schemaVersion":"ns-warehouse-validation-v1","baseCommit":BASE,"database":final.name,
          "bytes":final.stat().st_size,"sha256":h,"tableCounts":counts,"sourceCollectionChecks":source_receipts,
          "sourceShardsVerified":34,"tenderCsvExactRowMatches":33670,"supplierExactRowMatches":4658,
          "fiscalBalanceReconciles":True,"estimateRevisionCad":53592000,"foreignKeysPassed":True,
          "integrityPassed":True,"reopenedReadOnly":True,"nativeSitesImported":False,
          "limitations":["Retained public project projections, not freshly acquired publisher files.",
           "Observed schema paths are not fully understood source columns.",
           "No native Sites deployment or source collection authority.",
           "Award amount units/currency unresolved; no totals. Municipal and physician currencies/scales retain unknowns."]}
        (outdir/"validation.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(summary,indent=2))
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
if __name__ == "__main__":
    need(len(sys.argv)==2, "Usage: build_warehouse.py OUTPUT_DIR")
    build(Path(sys.argv[1]).resolve())
