"""Versioned historical entity context attached to the existing municipal state.

Bounded numerical facts from public publisher reporting; not raw-source captures,
current city conditions, model calibration, expenditure, or actual authority.
Source selection is frozen in each record so new sources do not rewrite history.
"""
import argparse
import json
from government import city_state as state, library_service_evidence as libraries, population_evidence

VERSION="reported-entity-context-v1"
PUBLIC_VERSION="public-reported-entity-context-v1"
CLASSIFICATION="historical_reported_entity_context_not_current_conditions"
AIRPORT_PATH="government/evidence/airport-passengers-2023-25/transcription.json"
AIRPORT_BLOB="fa9102e9da978ffed8dd9e22588ca781c109d14f"
AIRPORT_SIZE=1528
AIRPORT="airport-passengers-2023-25"
LIBRARY="library-services-2024-25"
KNOWN={AIRPORT:"2026-12-02",LIBRARY:"2026-12-02"}
LABELS={"domestic":"Domestic","transborder_us":"US transborder","international":"International","total":"Reported total"}
def need(ok,msg):state.require(ok,msg)

def airport_transcription(root=state.ROOT):
    raw=population_evidence.read(root,AIRPORT_PATH,8192)
    need(len(raw)==AIRPORT_SIZE and state.git_blob_hash(raw)==AIRPORT_BLOB,"Exact airport transcription bytes required")
    d=json.loads(raw)
    need(raw==state.canonical(d)+b"\n","Noncanonical airport transcription")
    need(d["schemaVersion"]=="airport-passenger-report-transcription-v1" and
         d["entityId"]=="halifax-stanfield-airport" and d["publisher"]=="Halifax International Airport Authority" and
         d["observedOn"]==KNOWN[AIRPORT] and d["originalSourceBytesRetained"] is False and
         d["originalSourceSha256"] is None and d["broadReuseLicenceEstablished"] is False and
         d["independentMeasurementCorroboration"] is False and d["automatedCollectionAuthorized"] is False,
         "Airport source scope mismatch")
    rows=d["rows"]
    need([r["year"] for r in rows]==[2023,2024,2025],"Exact calendar year scope required")
    for row in rows:
        need(set(row)=={"year",*LABELS} and all(type(row[k]) is int and 0<row[k]<10000000 for k in LABELS),"Invalid traffic count")
        need(sum(row[k] for k in ("domestic","transborder_us","international"))==row["total"],"Reported sector totals do not reconcile")
    rev=d["revision"];cmp=d["publisherComparison"]
    need(rev=={"previous2025Total":4140484,"revised2025Total":rows[-1]["total"],"previousSectorBreakdownRetained":False} and
         cmp["total2025"]==rows[-1]["total"] and cmp["internationalGrowthPercentAsReported"]=="19.8" and
         cmp["primaryTableInternationalGrowthPercentAsReported"]=="19.3" and cmp["discrepancyResolved"] is False,
         "Publisher revision or discrepancy must be preserved")
    return d,state.digest(raw)

def airport(root=state.ROOT):
    d,digest=airport_transcription(root)
    entity={"id":d["entityId"],"name":"Halifax Stanfield International Airport","type":"regional_transport_facility",
            "departmentId":"economy","sourceId":AIRPORT,"authorityPerimeter":"airport_authority_separate_from_hrm",
            "districtId":None,"geometry":None,"currentStatusVerified":False}
    facts=[]
    for r in d["rows"]:
        year=str(r["year"])
        for measure,label in LABELS.items():
            facts.append({"id":entity["id"]+":"+year+":"+measure,"entityId":entity["id"],"sourceId":AIRPORT,
                          "measure":measure,"label":label,"unit":"passenger movements","value":r[measure],
                          "validFrom":year+"-01-01","validThrough":year+"-12-31","knownOn":d["observedOn"],
                          "isReportedTotal":measure=="total","currentStatusVerified":False})
    source={"id":AIRPORT,"entityId":entity["id"],"publisher":d["publisher"],"knownOn":d["observedOn"],
            "transcriptionSha256":digest,"transcriptionGitBlob":AIRPORT_BLOB,"scope":d["scope"],
            "locators":[d["source"],{"url":d["publisherComparison"]["url"],"publishedOn":d["publisherComparison"]["publishedOn"],
                         "locator":"2025 highlights","method":"public_web_text_inspected"}],
            "revision":d["revision"],"comparison":d["publisherComparison"],"originalSourceBytesRetained":False,
            "independentMeasurementCorroboration":False,"modelAdmissionAllowed":False}
    return entity,source,facts

def library(root=state.ROOT):
    r=libraries.public_projection(root)
    entity={"id":r["entityId"],"name":"Halifax Public Libraries system","type":"municipal_service_system",
            "departmentId":"culture","sourceId":LIBRARY,"authorityPerimeter":"library_service_system",
            "districtId":None,"geometry":None,"currentStatusVerified":False}
    source={"id":LIBRARY,"entityId":entity["id"],"publisher":r["publisher"],"knownOn":r["availableByDate"],
            "transcriptionSha256":r["transcriptionSha256"],"transcriptionGitBlob":r["transcriptionGitBlob"],
            "scope":"Historical system-wide annual service counts","locators":r["sources"],
            "sourceProjectionId":r["projectionId"],"originalSourceBytesRetained":False,
            "independentMeasurementCorroboration":False,"modelAdmissionAllowed":False}
    facts=[{"id":f["id"],"entityId":entity["id"],"sourceId":LIBRARY,"measure":f["measure"],"label":f["label"],
            "unit":f["unit"],"value":f["value"],"validFrom":f["period"]["start"],"validThrough":f["period"]["endInclusive"],
            "knownOn":f["knownOn"],"isReportedTotal":False,"currentStatusVerified":False} for f in r["facts"]]
    return entity,source,facts

def extension(wrapper,*,source_ids,root=state.ROOT):
    base=state.verify_snapshot(wrapper);cutoff=base["cutoff"]
    need(wrapper==state.snapshot(root,cutoff),"Exact base state required")
    need(type(source_ids) is list and source_ids==sorted(set(source_ids)) and set(source_ids)<=set(KNOWN),"Explicit unique frozen source selection required")
    need(all(KNOWN[k]<=cutoff for k in source_ids),"Source not yet known at cutoff")
    entities=[];sources=[];facts=[]
    for k in source_ids:
        e,s,f=(airport(root) if k==AIRPORT else library(root))
        need(s["knownOn"]==KNOWN[k] and e["sourceId"]==k and all(x["entityId"]==e["id"] and x["sourceId"]==k and
             x["knownOn"]==s["knownOn"] and state.date(x["validFrom"])<=state.date(x["validThrough"])<state.date(x["knownOn"]) for x in f),
             "Entity or valid/known-time binding mismatch")
        entities.append(e);sources.append(s);facts.extend(f)
    need(len({x["id"] for x in entities})==len(entities) and len({x["id"] for x in facts})==len(facts),"Duplicate entity/fact identity")
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"sourceIds":source_ids},"entities":entities,"sources":sources,"facts":facts,
          "entityCount":len(entities),"factCount":len(facts),"sourceCount":len(sources),
          "currentCityConditions":None,"currentFinancialPosition":None,"currentServiceDemand":None,
          "modelAdmissionAllowed":False,"realWorldActionAllowed":False,"collectionAuthorized":False,
          "actualLedgerPostings":[],"decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},
          "limitations":["Publisher-reported activity is not unique resident population, municipal demand or a causal economic model.",
                         "Raw source documents and broad reuse permission are not retained; only bounded numerical facts and source identities are used.",
                         "Reported totals are redundant with their sector components and must not be added to those components.",
                         "No district, current capacity, municipal revenue or actual policy effect is inferred."]}
    return {"id":state.identity(body),"proposal":body}

def at_cutoff(root,cutoff):
    wrapper=state.snapshot(root,cutoff)
    return wrapper,extension(wrapper,source_ids=sorted(k for k in KNOWN if KNOWN[k]<=cutoff),root=root)

def public_projection(root=state.ROOT):
    _,r=at_cutoff(root,max(KNOWN.values()))
    body={"schemaVersion":PUBLIC_VERSION,"classification":CLASSIFICATION,"record":r,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,
          "collectionAuthorized":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,cutoff):
    _,r=at_cutoff(root,cutoff);p=r["proposal"]
    return {"entities":p["entities"],"sources":p["sources"],"facts":p["facts"]}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper,r=at_cutoff(root,cutoff)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff",required=True)
    parser.add_argument("--db",required=True,help="Explicit private SQLite database outside checkout")
    args=parser.parse_args();db=state.connect(args.db)
    try:print(json.dumps(execute(db,args.cutoff),indent=2))
    finally:db.close()
