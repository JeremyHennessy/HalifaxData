"""Read-only operational admission inventory. Never grants permission or fetches."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
PINS={
 "data/source-references/records.json":"0b51f63c17d60ad1214fa53660a74b67423f4cecdb6b7aa819d81b1b4fa8d47e",
 "data/source-references/publication-review.json":"35f03ca1aac284128831862f34f7629a4245915e80de543255de0c2e9f03f80a",
 "data/foundation.json":"9daa91dae039dc3c20e1cab6dc1cedb5951ba3e1af9613f63dacd4c7ef2b2958",
 "data/publication-review.json":"044d6626c4035781c34e3d76bdb42e18b8df18064308b8e0ee58b05b532ed32a"
}
WORKBOOK_SHA="62ba594e68f12f6ae32dd7e9380919c6a8c76062369ec232e0a1ceb475dbfb64"
WORKBOOK_IDENTITY_SHA="a7f94440ae2d42c19393a08cc0e1d3a48bc27b27a5153cb8600ecd6a4b275d7b"
# Dependency order for review only; not a source access queue.
REVIEW_PRIORITIES=(
 ("current_municipal_finance",("SI013","SI014","SI015","SI016","SI017","SI008","SI011")),
 ("district_geography",("SI040","SI051","SI052","SI121","SI122")),
 ("population_and_housing",("SI083","SI112","SI119","SI120","SI124","SI059","SI060","SI062")),
 ("public_assets_and_services",("SI053","SI054","SI055","SI056","SI065","SI088","SI089","SI090")),
 ("mobility",("SI069","SI070","SI071","SI072","SI073","SI074")),
 ("water_and_climate",("SI020","SI021","SI082","SI129","SI131","SI132","SI133"))
)
def need(ok,msg):
    if not ok: raise ValueError(msg)
def read(root,relative):
    p=Path(root)
    for part in relative.split("/"):
        need(part not in ("",".",".."),"Unsafe input path")
        p=p/part;need(not p.is_symlink(),"Symlink requires review")
    need(p.is_file() and p.stat().st_size<=8*1024*1024,"Missing or oversized input")
    raw=p.read_bytes()
    if relative in PINS:need(hashlib.sha256(raw).hexdigest()==PINS[relative],"Pinned evidence changed: "+relative)
    return json.loads(raw)
def inspect(root=ROOT):
    refs=read(root,"data/source-references/records.json")
    rr=read(root,"data/source-references/publication-review.json")
    foundation=read(root,"data/foundation.json")
    fr=read(root,"data/publication-review.json")
    mapping=read(root,"government/source-map.json")
    need(rr["status"]==fr["status"]=="accepted" and rr["bundleSha256"]==PINS["data/source-references/records.json"] and fr["bundleSha256"]==PINS["data/foundation.json"],"Review identity mismatch")
    original=refs["references"]
    rows=[[r["id"],r["titleAsInventory"],r["officialURL"],r["group"],r["jurisdiction"],r["inventoryPriority"]] for r in original]
    encoded=json.dumps(rows,ensure_ascii=False,separators=(",",":")).encode()
    need(hashlib.sha256(encoded).hexdigest()==WORKBOOK_IDENTITY_SHA,"Original workbook identity fingerprint mismatch")
    need(len(rows)==139 and len({r[0] for r in rows})==139 and len({r[2] for r in rows})==121,"Original count mismatch")
    need(Counter(r[5] for r in rows)=={"P0":47,"P1":67,"P2":22,"P3":3},"Priority counts mismatch")
    need(mapping["workbookSha256"]==WORKBOOK_SHA and len(mapping["mapping"])==139,"Department map mismatch")
    mapped={r["id"]:r for r in mapping["mapping"]}
    need(len(mapped)==139 and set(mapped)=={r["id"] for r in original},"Department map identity mismatch")
    metadata={r["inventoryId"]:r for r in foundation["sources"] if r["inventoryId"] is not None}
    need(len(metadata)==139,"Foundation reference count mismatch")
    holds=defaultdict(list)
    exact=defaultdict(list)
    entries=[]
    for r in original:
        rid=r["id"];f=metadata[rid];m=mapped[rid]
        need(f["url"]==r["officialURL"]==m["originalURL"] and f["title"]==r["titleAsInventory"]==m["title"] and f["priority"]==r["inventoryPriority"]==m["priority"] and f["jurisdiction"]==r["jurisdiction"]==m["jurisdiction"],"Reference identity mismatch: "+rid)
        need(m.get("availabilityNote")==r["availabilityNote"],"Pause note changed: "+rid)
        need(bool(m["departments"]) and set(m["departments"])<=set(mapping["departments"]),"Department assignment invalid")
        expected={"reviewedSubset":r["reviewedSubsetAvailable"],"retainedCapture":r["retainedCaptureEvidenceVerified"],"normalizedSubset":r["normalizedSubsetAvailable"],"publishedSubset":r["publishedSubsetAtCheckpoint"],"ongoingRefresh":r["ongoingRefreshVerified"]}
        need(m["coverageAtFrozenCheckpoint"]==expected,"Frozen stage changed: "+rid)
        if r["availabilityNote"]:holds[r["officialURL"]].append({"id":rid,"statement":r["availabilityNote"]})
        h=[x for x in f["limitations"] if "access hold" in x.lower()]
        if h:exact[f["url"]].append({"id":rid,"statements":h})
        entries.append({"id":rid,"kind":"original_reference","url":r["officialURL"],"title":r["titleAsInventory"],
                        "departments":m["departments"],"priority":r["inventoryPriority"],"publisher":f.get("publisher"),
                        "accessClassAtInventory":f.get("accessClass"),"formatAtInventory":f.get("format"),
                        "geographyAtInventory":f.get("geography"),"suggestedCadenceNotSchedule":f.get("suggestedCadence"),
                        "limitations":f["limitations"],"historicalEvidence":expected,
                        "originalVerificationClaim":f["provenance"]["originalVerificationClaim"]})
    for f in foundation["sources"]:
        if f["inventoryId"] is not None:continue
        h=[x for x in f["limitations"] if "access hold" in x.lower()]
        if h:exact[f["url"]].append({"id":f["id"],"statements":h})
        entries.append({"id":f["id"],"kind":"supplementary_fiscal_document","url":f["url"],"title":f["title"],
                        "departments":["treasury","audit"],"priority":f["priority"],"publisher":f.get("publisher"),
                        "accessClassAtInventory":None,"formatAtInventory":f["format"],"geographyAtInventory":f["geography"],
                        "suggestedCadenceNotSchedule":None,"limitations":f["limitations"],"historicalEvidence":None,
                        "originalVerificationClaim":"Bounded reviewed primary text; source binary not retained in this foundation"})
    need(len(entries)==143 and len({e["id"] for e in entries})==143,"Reference identity count")
    for e in entries:
        url=e["url"]
        # Preserve exact URL identity; never widen or erase historical restrictions.
        e.update({"retainedPauseNotes":holds.get(url,[]),"retainedExactAccessHoldStatements":exact.get(url,[]),
                  "accessHistoryComplete":False,"currentAccessibility":None,"currentLicenseVerified":False,
                  "privacyReviewComplete":False,"schemaVerifiedForNewAcquisition":False,
                  "sourcePublicationDate":None,"lastSuccessfulAcquisition":None,"recordCount":None,"countingUnit":None,
                  "registeredJob":None,"refreshVerified":False,"collectionAuthorized":False,
                  "publicationAllowed":False,"modelReadiness":"not_established_by_reference_inventory",
                  "reviewStatus":"retained_pause_or_exact_hold" if url in holds or url in exact else "unknown_history_requires_operational_review"})
        need(urlsplit(url).scheme in ("http","https"),"Unsupported original URL")
    indexed={e["id"]:e for e in entries}
    groups=[{"dependency":name,"references":[{"id":rid,"reviewStatus":indexed[rid]["reviewStatus"]} for rid in ids],"collectionAuthorized":False} for name,ids in REVIEW_PRIORITIES]
    return {"schemaVersion":"government-source-admission-v1","classification":"offline_historical_inventory_not_operational_admission",
            "workbookSha256":WORKBOOK_SHA,"workbookIdentityFingerprint":WORKBOOK_IDENTITY_SHA,
            "referenceCheckpoint":refs["evidenceCatalogCheckpointAt"],"originalReferences":139,"originalDistinctURLs":121,
            "supplementaryFiscalDocuments":4,"pausedOriginalReferenceNotes":sum(len(v) for v in holds.values()),
            "distinctOriginalURLsWithPauseNotes":len(holds),"exactHoldStatementReferences":sum(len(v) for v in exact.values()),
            "distinctExactHeldURLs":len(exact),"distinctURLsWithEitherHistoricalRestriction":len(set(holds)|set(exact)),
            "entries":entries,"dependencyOrderedReview":groups,"collectionAuthorized":False,"publicationAllowed":False,
            "sourceRequestsMade":0,"canonicalStateInspected":False,"canonicalHistoryComplete":False,
            "limits":["Original evidence catalogue is frozen, not current source health.","Published checkpoint and reviewed subsets do not establish permission to refresh.","A pause note may concern a retrieval path, not necessarily a publisher-wide or exact URL hold.","Null means not established by this diagnostic; existing histories must be reconciled before collection.","This report neither activates nor modifies the existing collector or schedules."]}

if __name__=="__main__":
    print(json.dumps(inspect(),indent=2))
