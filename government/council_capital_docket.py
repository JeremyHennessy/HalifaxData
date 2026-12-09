"""Dated council proposal metadata and a primary tender notice; not decisions."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/council-capital-docket-context.json"
BLOB="52a3f2c07fc33f2f2632c3922877efa70ce7ce84"
SIZE=4162
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","primaryCouncilResolutionVerified","primaryAwardVerified","actualDecisionAdopted","simulatedDecisionAdopted")
EXPECTED=(("council-2026-12-01-15-2-1","CB200014","CB000088",675000,None,None),("council-2026-12-01-15-2-2","CR000007","CAPPOOL",250000,6363838,"HRM-2025-0149"))
HOLD_ID="civic-lens-dec1-english-index-render"
HOLD_URL="https://civic-lens.ca/nova-scotia/halifax/halifax/meetings/2026-12-01-halifax-regional-council"

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact council docket research record required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical council docket context")
    state.require(d["schemaVersion"]=="council-capital-docket-context-v1" and d["classification"]=="dated_secondary_agenda_proposals_and_primary_tender_notice_not_decisions" and d["knownOn"]==KNOWN and d["meetingOn"]=="2026-12-01" and all(d[k] is False for k in FLAGS) and d["sourceAmountScale"]==1 and d["sourceCurrencySymbol"]=="$" and d["currencyCode"] is None and d["actualLedgerPostings"]==[],"Council docket authority or scope mismatch")
    sources=d["sources"]
    state.require(len(sources)==2 and sources[0]["id"]=="municipal-tender" and sources[0]["role"]=="primary_public_tender_notice" and sources[0]["url"]=="https://halifax.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/99ec5127-17cc-4701-9dd8-3c3305a20977" and sources[1]["id"]=="agenda-index" and sources[1]["role"]=="secondary_agenda_index_not_official_minutes" and sources[1]["url"]=="https://civic-lens.ca/nouvelle-ecosse/halifax/halifax/meetings/2026-12-01-halifax-regional-council" and all(s["observedOn"]==KNOWN for s in sources),"Council docket source mismatch")
    t=d["tender"]
    state.require(t["sourceId"]=="municipal-tender" and t["projectId"]=="CR000007" and t["projectIdSource"]=="agenda-index" and t["tenderId"]=="HRM-2025-0149" and t["publishedOn"]=="2026-07-22" and t["closedOn"]=="2026-09-22" and t["questionDeadlineOn"]=="2026-09-04" and t["portalStatus"]=="Closed" and t["noticeDurationMonths"]==36 and all(t[k] is None for k in ("actualAward","actualContractValue","projectCompletionOn")),"Tender metadata mismatch")
    keys=("id","projectId","fundingSourceId","proposedBudgetIncrease","proposedTenderAmount","tenderId")
    state.require(tuple(tuple(x[k] for k in keys) for x in d["proposals"])==EXPECTED and all(x["sourceId"]=="agenda-index" and x["adopted"] is None and x["netHstIncluded"] is True and x["route"] in ("money","delivery") for x in d["proposals"]),"Council proposal stage mismatch")
    h=d["accessObservation"]
    state.require(h["id"]==HOLD_ID and h["url"]==HOLD_URL and h["observedOn"]==KNOWN and h["result"]=="research_renderer_unavailable" and h["httpStatus"] is None and all(h[k] is False for k in ("sourceBytesRetained","retryAllowed","collectionAuthorized")),"Council index restriction must remain held")
    return d,raw

def historical_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-council-capital-docket-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}

# Later separately pinned factual rendering; preserve the historical projection.
AWARD_PATH="government/research/20261209/wrights-cove-tender-award-followup.json"
AWARD_BLOB="86f7e999ad8084cd0fd100864b6cc7e96fa76ccd"
AWARD_SIZE=1297
AWARD_KNOWN="2026-12-09"

def award_followup(root=state.ROOT):
    raw=population_evidence.read(root,AWARD_PATH,8192)
    state.require(len(raw)==AWARD_SIZE and state.git_blob_hash(raw)==AWARD_BLOB,"Exact Wrights Cove award research record required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical award research record")
    state.require(d["knownOn"]==AWARD_KNOWN and d["tenderId"]=="HRM-2025-0149" and d["portalStatus"]=="Awarded" and d["reportedAwardOn"]=="2026-12-01" and d["reportedAwardDisplayed"]==6127500 and d["vendorSummaryTableConflict"] is True and d["priorCouncilProposalDisplayed"]==6363838,"Award research stage mismatch")
    state.require(all(d[k] is None for k in ("currencyCode","taxBasis","councilResolution","executedContractValue","actualExpenditure","outstandingCommitments","currentAppropriation","actualDeliveryOn")) and all(d[k] is False for k in ("sourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted")) and d["actualLedgerPostings"]==[],"Award research cannot establish financial authority")
    return {"availableByDate":AWARD_KNOWN,"sourceGitBlob":AWARD_BLOB,"sourceRecordSha256":state.digest(raw),"record":d}

def public_projection(root=state.ROOT):
    historical=historical_projection(root)
    body={k:v for k,v in historical.items() if k!="projectionId"}
    body["priorProjectionId"]=historical["projectionId"]
    body["awardFollowup"]=award_followup(root)
    return {**body,"projectionId":state.identity(body)}
