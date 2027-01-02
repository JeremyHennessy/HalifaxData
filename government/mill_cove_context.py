"""Bounded public announcement and engagement context, not current project accounts."""
import json
from government import city_state as state, population_evidence

PATH = "government/research/20261204/mill-cove-ferry-context.json"
BLOB = "830dc40fa38e10ba12df0deae88f87156424f724"
SIZE = 4117
KNOWN = "2026-12-04"
FLAGS = ("originalSourceBytesRetained", "broadReuseLicenceEstablished",
         "sourceContentPublicationAllowed", "collectionAuthorized", "modelAdmissionAllowed",
         "realWorldActionAllowed", "actualDecisionAdopted", "simulatedDecisionAdopted")
EXPECTED = (("federal",155686984),("province",65000000),("municipality",38974016))
HOLD_ID = "hrm-mill-cove-project-update-render"
HOLD_URL = "https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=3859"

def transcription(root=state.ROOT):
    raw = population_evidence.read(root, PATH, 16384)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB, "Exact Mill Cove research record required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n", "Noncanonical Mill Cove research record")
    state.require(d["schemaVersion"]=="mill-cove-ferry-funding-context-v1"
                  and d["classification"]=="dated_public_announced_funding_and_engagement_metadata_not_current_project_accounts"
                  and d["projectId"]=="mill-cove-ferry-phase-2" and d["knownOn"]==KNOWN
                  and d["announcedOn"]=="2024-03-04" and all(d[k] is False for k in FLAGS)
                  and d["sourceAmountScale"]==1 and d["sourceCurrencySymbol"]=="$"
                  and all(d[k] is None for k in ("currencyCode","currentProjectCost","currentFundingAvailable","currentSpend","currentCompletionDate"))
                  and d["actualLedgerPostings"]==[], "Mill Cove scope or authority mismatch")
    sources={s["id"]:s for s in d["sources"]}
    state.require(len(sources)==len(d["sources"])==3 and set(sources)=={"federal-20240304","province-20240304","engage-20261116"}
                  and sources["federal-20240304"]["publishedOn"]==sources["province-20240304"]["publishedOn"]=="2024-03-04"
                  and sources["engage-20261116"]["publishedOn"]=="2026-11-16", "Mill Cove source chronology mismatch")
    state.require(tuple((f["id"],f["amount"]) for f in d["funding"])==EXPECTED
                  and all(type(f["amount"]) is int and f["sourceId"]=="federal-20240304" for f in d["funding"])
                  and sum(f["amount"] for f in d["funding"])==259661000, "Announced funding identity mismatch")
    s,e,h=d["announcedScope"],d["engagement"],d["accessObservation"]
    state.require(s["electricVessels"]==5 and s["terminals"]==2 and s["maintenanceFacility"] is True
                  and s["roadAndRailCrossingConnection"] is True
                  and s["originalExpectedCompletionFiscalYear"]=="2027/28"
                  and s["federalContributionConditionalOnEnvironmentalAssessmentAndIndigenousConsultation"] is True,
                  "Announced scope mismatch")
    state.require(e["classification"]=="publisher_reported_land_use_engagement_completion_not_ferry_completion"
                  and e["round"]==2 and e["eventOn"]=="2026-11-04" and e["reportedCompleteOn"]=="2026-11-16"
                  and e["sourceId"]=="engage-20261116" and e["participantCount"] is None
                  and all(e[k] is False for k in ("representativeEngagementEstablished","planningDecisionAuthenticated","constructionMilestoneAuthenticated")),
                  "Land-use engagement scope mismatch")
    state.require(h["id"]==HOLD_ID and h["url"]==HOLD_URL and h["observedOn"]==KNOWN
                  and h["result"]=="research_renderer_unavailable" and h["httpStatus"] is None
                  and all(h[k] is False for k in ("sourceBytesRetained","retryAllowed","collectionAuthorized")),
                  "Mill Cove restriction must remain held")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-mill-cove-ferry-context-v1","availableByDate":KNOWN,
          "sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,
          "announcedContributionTotal":sum(x["amount"] for x in d["funding"]),
          "collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,
          "sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
