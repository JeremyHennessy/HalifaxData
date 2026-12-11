"""Export metadata only from the validated offline NS warehouse. No publisher calls.
Usage: python3 warehouse/tools/export_catalogue.py DATABASE OUTPUT_DIR
"""
import csv
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parents[2]
INTAKE=ROOT/"warehouse/intake"
def read(p): return json.loads(p.read_text(encoding="utf-8"))
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def quote(s): return '"' + s.replace('"','""') + '"'
def public_url(s):
    if not isinstance(s,str): return None
    p=urlparse(s)
    return s if p.scheme=="https" and p.hostname and not p.username and not p.password and p.hostname not in ("localhost","127.0.0.1") else None
def date_field(v):
    if isinstance(v,str) and len(v)>=10:
        try: return datetime.fromisoformat(v.replace("Z","+00:00")).isoformat()
        except ValueError: return None
    return None
def unix_field(v):
    if isinstance(v,(int,float)) and not isinstance(v,bool):
        try: return datetime.fromtimestamp(v,timezone.utc).isoformat()
        except (ValueError,OverflowError,OSError): return None
    return None

META={
 "warehouse_metadata":{"name":"Warehouse metadata key.","value":"Recorded build metadata value; not a publisher observation."},
 "source_registry":{"source_id":"Stable source registry ID, not an entity identifier.","title":"Registered source title.","url":"Registered source URL, not proof of availability.","record_json":"Original registered source metadata and status as JSON."},
 "evidence_records":{"evidence_id":"Stable evidence record identifier.","source_id":"Source registry ID for this evidence.","record_json":"Retained evidence locator, review status and limitations as JSON."},
 "fiscal_field_dictionary":{"field_name":"Fiscal fact column name.","definition":"Documented field meaning and interpretation."},
 "fiscal_metric_dictionary":{"metric":"Controlled fiscal metric identifier.","definition":"Documented fiscal metric meaning."},
 "fact_relationships":{"relationship_id":"Stable relationship record identifier.","record_json":"Retained fact-comparison relationship, evidence and limitations as JSON; not necessarily a foreign key."},
 "reported_symbols":{"symbol_id":"Stable source-symbol record identifier.","record_json":"Source display token, accounting context and interpretation as JSON; a dash is not zero."},
 "investigations":{"investigation_id":"Stable research investigation identifier.","record_json":"Reviewed investigation question, evidence, assumptions and limits as JSON."},
 "collection_registry":{"collection_id":"Stable reviewed collection ID.","title":"Reviewed collection title.","source_path":"Retained repository projection path, not publisher download URL.","expected_sha256":"Expected hash of retained projection bytes.","scope":"Reviewed scope and restrictions.","review_id":"Recorded review identifier.","reported_count":"Source-specific reviewed count; not necessarily table rows.","count_unit":"Meaning of the collection count.","record_json":"Retained collection metadata as JSON."},
 "observed_field_profiles":{"collection_id":"Reviewed collection ID.","json_path":"Structurally observed path in retained JSON; not necessarily a publisher field.","observed_types_json":"Observed JSON type counts as JSON.","present_count":"Count of observed occurrences of the path.","element_count":"Count of array elements if reported.","semantic_status":"Recorded semantic review status; structural observation is not a definition."},
 "normalized_field_dictionary":{"table_name":"Normalized table name.","field_name":"Normalized column name.","source_path":"Recorded source field or path.","field_type":"Documented semantic or source type.","definition":"Documented meaning, restrictions and interpretation."},
 "retained_collection_documents":{"path":"Retained repository document path.","sha256":"SHA-256 of retained projection bytes.","bytes":"Length of retained projection in bytes.","payload":"Original retained projection bytes; excluded from this metadata-only export."}
}
def export(database,out):
    receipt=read(INTAKE/"validated-warehouse-receipt-20261211.json")
    profile=read(INTAKE/"collection-profiles-v2.json")
    discovery=read(INTAKE/"discovery/20261211-source-review.json")
    financial=read(INTAKE/"financial/financial-tables-v2.json")
    procurement=read(INTAKE/"procurement/data-dictionary.json")
    db=sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True)
    db.row_factory=sqlite3.Row
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    definitions={}
    for row in db.execute("SELECT * FROM normalized_field_dictionary"):
        definitions[(row["table_name"],row["field_name"])]=(row["definition"],row["source_path"],row["field_type"],"documented_normalized")
    for row in db.execute("SELECT * FROM fiscal_field_dictionary"):
        definitions[("fiscal_facts",row["field_name"])]=(row["definition"],None,None,"documented_fiscal")
    for t,columns in META.items():
        for name,definition in columns.items():
            definitions[(t,name)]=(definition,None,None,"technical_definition")
    tables=[]; columns=[]; relations=[]
    for (table,) in db.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        count=db.execute("SELECT count(*) FROM "+quote(table)).fetchone()[0]
        info=list(db.execute("PRAGMA table_info("+quote(table)+")"))
        keys=list(db.execute("PRAGMA foreign_key_list("+quote(table)+")"))
        groups={}
        for k in keys:
            groups.setdefault(k["id"],[]).append(k)
        for g in groups.values():
            g.sort(key=lambda x:x["seq"])
            relations.append({"fromTable":table,"fromColumns":[x["from"] for x in g],"toTable":g[0]["table"],"toColumns":[x["to"] for x in g],"kind":"enforced_foreign_key","note":"SQLite foreign key; integrity checked. Does not establish real-world payment, ownership or delivery."})
        unique=[]
        for idx in db.execute("PRAGMA index_list("+quote(table)+")"):
            if idx["unique"]:
                names=[x["name"] for x in db.execute("PRAGMA index_info("+quote(idx["name"])+")")]
                unique.append(names)
        missing=0
        for c in info:
            d=definitions.get((table,c["name"]))
            if d is None:
                d=(None,None,None,"meaning_unreviewed")
                missing+=1
            links=[{"table":r["toTable"],"column":r["toColumns"][r["fromColumns"].index(c["name"])]} for r in relations if r["fromTable"]==table and c["name"] in r["fromColumns"]]
            columns.append({"table":table,"name":c["name"],"sqliteType":c["type"],"primaryKeyOrder":c["pk"],"notNullDeclared":bool(c["notnull"]),"definition":d[0],"sourceField":d[1],"sourceType":d[2],"definitionStatus":d[3],"links":links})
        tables.append({"name":table,"rows":count,"columns":len(info),"undefinedColumns":missing,"uniqueKeys":unique})
    # Compare the table counts to the recorded validated baseline, not only to the current database.
    counts={t["name"]:t["rows"] for t in tables}
    for t,n in receipt["receipt"]["tableCounts"].items():
        assert counts[t]==n,(t,counts[t],n)
    relations.extend([
      {"fromTable":"appropriation_clauses","fromColumns":["order_id"],"toTable":"appropriation_orders","toColumns":["order_id"],"kind":"reviewed_source_relationship","note":"Source-package check: one order to many clauses; amounts reconcile for two orders. Authorization is not payment.","checks":financial["relationships"]["appropriation_order_clauses"]["checks"]},
      {"fromTable":"health_expense_cells","fromColumns":[],"toTable":"health_expense_cells","toColumns":[],"kind":"reviewed_accounting_relationship","note":"Service and object classifications reconcile to the same consolidated total. Do not add them.","checks":financial["relationships"]["health_same_total_links"]},
      {"fromTable":"federal_transfer_cells","fromColumns":[],"toTable":"budget_cells","toColumns":[],"kind":"reviewed_context_mapping","note":"Selected program/year mappings, not shared transaction identifiers or consolidated accounting reconciliation."},
      {"fromTable":"municipal_operating_observations","fromColumns":["municipalityLabel","municipalityType","fiscalYearLabel"],"toTable":"municipal_capital_rows","toColumns":[],"kind":"candidate_not_approved","note":"Requires historical entity and period crosswalk plus accounting-basis checks; do not join or aggregate automatically."},
      {"fromTable":"physician_payment_categories","fromColumns":[],"toTable":"health_expense_cells","toColumns":[],"kind":"prohibited_unverified_join","note":"Currency, category overlap, scope and accounting stage unresolved; no join or combined expenditure total."},
      {"fromTable":"tender_observations","fromColumns":[],"toTable":"fiscal_facts","toColumns":[],"kind":"prohibited_unverified_join","note":"Award observations are not payments. No common contract/payment/authorization identifier established."}
    ])
    # No inferred collection timestamp: separate exact source capture, publisher update, and review.
    collections=[]
    for c in profile["collections"]:
        p=ROOT/c["dataPath"]
        assert digest(p)==c["dataSha256"]
        doc=read(p)
        s=doc.get("source",{}) if isinstance(doc,dict) else {}
        if not isinstance(s,dict): s={}
        collections.append({"id":c["id"],"title":c["title"],"reviewedOn":c["reviewedOn"],"scope":c["scope"],"count":c["count"],"countUnit":c["countUnit"],"path":c["dataPath"],"sha256":c["dataSha256"],"sourceURLs":[u for raw in c["sourceURLs"] if (u:=public_url(raw))],"scheduledRefresh":c["scheduledRefreshConfigured"],"completeCoverage":c["completeSourceCoverage"],"capturedAt":date_field(s.get("capturedAt")),"publisherRowsUpdatedAt":unix_field(s.get("sourceRowsUpdatedAtUnix")),"status":"retained_reviewed_projection"})
    sources=[]
    for r in db.execute("SELECT source_id,title,url,record_json FROM source_registry ORDER BY source_id"):
        s=json.loads(r["record_json"])
        sources.append({"id":r["source_id"],"title":r["title"],"url":public_url(r["url"]),"publisher":s.get("publisher"),"group":s.get("group"),"format":s.get("format"),"cadence":s.get("suggestedCadence"),"status":s.get("status"),"limitations":s.get("limitations",[]),"geography":s.get("geography")})
    discovered=[]
    for s in discovery["sources"]:
        a=s.get("acquisition",{})
        discovered.append({"id":s["id"],"title":s["title"],"publisher":s.get("publisher"),"url":public_url(s.get("metadataURL")),"metadataUpdated":s.get("metadataUpdated"),"coverage":s.get("coverage"),"cadence":s.get("refresh"),"acquisition":{k:a.get(k) for k in ("attempted","result","httpStatus","sourceBytesRetained","retryAllowed","publicationAllowed")},"fields":s.get("fields",[]),"possibleRelationship":s.get("possibleRelationship"),"limitations":s.get("limitations",[])})
    observed=[{"collection":p["id"],"path":f["path"],"types":f["types"],"present":f["present"],"elementCount":f.get("elementCount"),"definitionStatus":f["semanticStatus"]} for p in profile["profiles"] for f in p["fields"]]
    assert len(observed)==counts["observed_field_profiles"]
    metrics=[dict(r) for r in db.execute("SELECT metric,definition FROM fiscal_metric_dictionary ORDER BY metric")]
    output={"schemaVersion":"ns-warehouse-catalogue-v1","baseCommit":receipt["receipt"]["baseCommit"],"databaseSha256":digest(database),"baselineDatabaseSha256":receipt["receipt"]["sha256"],"exactBaselineDatabaseHash":digest(database)==receipt["receipt"]["sha256"],"validationRun":receipt["validation"]["workflowRun"],"reviewDate":discovery["reviewDate"],"tables":tables,"columns":columns,"relationships":relations,"collections":collections,"sources":sources,"discovered":discovered,"observedPaths":observed,"metrics":metrics,"limitations":["Metadata-only offline export from retained reviewed projections. No fresh publisher acquisition or native Sites import is established.","Review date, capture date, publisher update date and observation period are separate. Unknown dates are not fresh.","Source registry status is inherited; a registered URL is not a live feed. Source-specific holds remain in force.","Structural JSON paths are not a complete semantic publisher dictionary; unreviewed definitions and joins remain explicit.","Record counts use different grains and must not be added as unique records or transactions."]}
    assert sum(t["columns"] for t in tables)==len(columns)
    assert len({(c["table"],c["name"]) for c in columns})==len(columns)
    assert len(sources)==counts["source_registry"] and len(collections)==counts["collection_registry"]
    out.mkdir(parents=True,exist_ok=True)
    (out/"catalogue.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    # CSV for a portable column dictionary; no publisher observation values.
    with (out/"columns.csv").open("w",encoding="utf-8",newline="") as f:
        fields=["table","name","sqliteType","primaryKeyOrder","notNullDeclared","definition","sourceField","sourceType","definitionStatus","links"]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for c in columns:
            w.writerow({**c,"links":json.dumps(c["links"],ensure_ascii=False)})
    print(json.dumps({"tables":len(tables),"physicalColumns":len(columns),"undefinedPhysicalColumns":sum(t["undefinedColumns"] for t in tables),"observedPaths":len(observed),"sources":len(sources),"collections":len(collections),"discovered":len(discovered),"relationships":len(relations),"exactBaselineDatabaseHash":output["exactBaselineDatabaseHash"]}))
    db.close()

if __name__=="__main__":
    export(Path(sys.argv[1]),Path(sys.argv[2]))
