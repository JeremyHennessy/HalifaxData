"""Bounded historical municipal service facts, not raw source acquisition.

Two publisher documents were separately inspected as rendered pages. Matching
reported facts are useful historical context, not independent measurements.
No source transport, personal records, PDF republication, or model admission.
"""
import json
from government import city_state as state, population_evidence

PATH="government/evidence/library-services-2024-25/transcription.json"
BLOB="887f2cb153d3f3bd851b394052a0999ccada8807"
SIZE=1739
VERSION="public-library-service-context-v1"
CLASSIFICATION="cross_reported_historical_service_counts_not_raw_capture"
ENTITY="halifax-public-libraries-system"
MEASURES={
    "visits":("In-person library visits","visits"),
    "wifi_connections":("Wireless network connections","connections"),
    "physical_circulation":("Physical item circulation","items"),
    "digital_circulation":("Digital item circulation","items"),
    "preschool_literacy_events":("Preschool literacy events","events"),
}
EXPECTED={"visits":2824502,"wifi_connections":5677196,"physical_circulation":2597147,"digital_circulation":2195964,"preschool_literacy_events":932}
def need(ok,msg):state.require(ok,msg)

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    need(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact transcription bytes required")
    d=json.loads(raw)
    need(raw==state.canonical(d)+b"\n","Noncanonical transcription")
    need(d["schemaVersion"]=="library-service-cross-report-transcription-v1" and
         d["classification"]=="bounded_public_facts_transcribed_from_two_publisher_documents" and
         d["publisher"]=="Halifax Public Libraries" and d["entityId"]==ENTITY and
         d["period"]=={"label":"2024-25","start":"2024-04-01","endInclusive":"2025-03-31"} and
         d["observedOn"]=="2026-12-02" and d["originalSourceBytesRetained"] is False and
         d["originalSourceSha256"] is None and d["independentMeasurementCorroboration"] is False and
         d["automatedCollectionAuthorized"] is False and d["broadReuseLicenceEstablished"] is False,
         "Source context mismatch")
    docs=d["documents"]
    need(len(docs)==2 and [x["id"] for x in docs]==["annual-report-infographic","library-board-minutes"] and
         [x["pdfPage"] for x in docs]==[1,4] and all(x["method"]=="public_page_image_and_text_inspected" for x in docs),
         "Source locator mismatch")
    need(all(x["values"]==EXPECTED and all(type(v) is int and v>0 for v in x["values"].values()) for x in docs),
         "Cross-reported factual values differ")
    h=d["accessObservation"]
    need(h["url"]==d["periodMetadata"]["url"] and h["result"]=="robot_verification_challenge_requires_javascript" and
         h["httpStatus"] is None and h["rawResponseRetained"] is False and h["retryAllowed"] is False,
         "Access restriction changed")
    return d,state.digest(raw)

def public_projection(root=state.ROOT):
    d,digest=transcription(root)
    wrapper=state.snapshot(root,d["observedOn"])
    facts=[{"id":ENTITY+":2024-25:"+k,"measure":k,"label":label,"unit":unit,
            "value":EXPECTED[k],"period":d["period"],"knownOn":d["observedOn"],
            "sourceDocumentIds":[x["id"] for x in d["documents"]],"currentStatusVerified":False}
           for k,(label,unit) in MEASURES.items()]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,
          "publisher":d["publisher"],"entityId":ENTITY,"departmentId":"culture",
          "period":d["period"],"availableByDate":d["observedOn"],"snapshotId":wrapper["id"],
          "transcriptionSha256":digest,"transcriptionGitBlob":BLOB,
          "sources":[{k:x[k] for k in ("id","url","pdfPage","method")} for x in d["documents"]],
          "periodMetadata":d["periodMetadata"],"facts":facts,"factCount":len(facts),
          "sourceReportsAgree":True,"independentMeasurementCorroboration":False,
          "originalSourceBytesRetained":False,"originalSourceSha256":None,
          "currentServiceDemand":None,"currentCapacity":None,"districtAllocation":None,
          "actualLedgerPostings":[],"modelAdmissionAllowed":False,"collectionAuthorized":False,
          "realWorldActionAllowed":False,"accessObservation":d["accessObservation"],
          "limitations":["Historical annual reported counts; repeated visits, connections and item transactions are not unique residents.",
                         "Both documents report the same publisher's annual statistics; agreement is not independent measurement.",
                         "Original document binaries and broad reuse licence are not established. Only five numerical facts, original short labels and source locators are projected.",
                         "Board PDF filename and visible meeting-date heading differ; page locator retained without inferring meeting date.",
                         "No current service demand, capacity, district allocation, budget or policy effect is inferred. The website challenge is preserved; no retry authorized."]}
    return {**body,"projectionId":state.identity(body)}

if __name__=="__main__":print(json.dumps(public_projection(),indent=2))
