"""Selected public draft-budget facts from extracted PDF text, not adopted accounts."""
import json
from government import city_state as state, population_evidence

PATH = "government/research/20261204/transit-draft-budget.json"
BLOB = "e3da51ee1cd874258184351462981bbe0d5279f2"
SIZE = 5336
KNOWN = "2026-12-04"
FALSE_FLAGS = ("originalSourceBytesRetained", "sourceContentPublicationAllowed",
               "independentReviewCompleted", "primaryResolutionAuthenticated",
               "adoptedBudgetAuthenticated", "modelAdmissionAllowed", "collectionAuthorized",
               "realWorldActionAllowed")
URL = "https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=4107"

def derive(d):
    rows = d["totals"]
    prior, draft = rows[1], rows[3]
    residuals = [x["expenditure"]-x["revenueMagnitude"]-x["reportedNet"] for x in rows]
    result = {
        "netResiduals": residuals,
        "draftRevenueSum": sum(x["amount"] for x in d["draftRevenue"]),
        "draftServiceNetSum": sum(x["amount"] for x in d["draftServiceNet"]),
        "operatingChangesSum": sum(x["amount"] for x in d["changes"]),
        "draftGrossExpenditureIncrease": draft["expenditure"]-prior["expenditure"],
        "draftRevenueIncrease": draft["revenueMagnitude"]-prior["revenueMagnitude"],
        "draftNetIncrease": draft["reportedNet"]-prior["reportedNet"],
    }
    state.require(result == {
        "netResiduals":[1,0,0,0], "draftRevenueSum":91448600,
        "draftServiceNetSum":66564100, "operatingChangesSum":3101500,
        "draftGrossExpenditureIncrease":10154700, "draftRevenueIncrease":7053200,
        "draftNetIncrease":3101500}, "Draft budget reconciliation mismatch")
    state.require(result["draftRevenueSum"] == draft["revenueMagnitude"]
                  and result["draftServiceNetSum"] == draft["reportedNet"]
                  and result["operatingChangesSum"] == result["draftNetIncrease"] == d["reportedNetChange"]
                  and result["draftGrossExpenditureIncrease"]-result["draftRevenueIncrease"] == result["draftNetIncrease"],
                  "Net budget bridge mismatch")
    return result

def transcription(root=state.ROOT):
    raw = population_evidence.read(root, PATH, 16384)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB, "Exact draft transit budget record required")
    d = json.loads(raw)
    state.require(raw == state.canonical(d)+b"\n", "Noncanonical draft transit budget")
    state.require(d["schemaVersion"]=="transit-draft-budget-transcription-v1"
                  and d["classification"]=="primary_pdf_text_extraction_not_byte_qualified_draft_budget"
                  and d["knownOn"]==KNOWN and d["reportOn"]=="2026-02-04"
                  and d["meetingOn"]=="2026-02-11" and d["fiscalLabel"]=="2026/27"
                  and all(d[k] is False for k in FALSE_FLAGS) and d["actualLedgerPostings"]==[]
                  and all(d[k] is None for k in ("currencyCode","currentAuditedPosition","verifiedSavings"))
                  and d["sourceAmountScale"]==1 and d["sourceCurrencySymbol"]=="$", "Draft budget scope mismatch")
    s, h = d["source"], d["accessObservation"]
    state.require(s["url"]==h["url"]==URL and s["documentId"]==4107 and s["item"]=="6"
                  and s["pageImagesVerified"] is False and s["originalSourceBytesRetained"] is False
                  and s["originalSourceSha256"] is None and s["independentReviewCompleted"] is False
                  and h["id"]=="hrm-transit-draft-2026-27-page-render" and h["observedOn"]==KNOWN
                  and h["result"]=="research_renderer_unavailable" and h["httpStatus"] is None
                  and h["sourceBytesRetained"] is False and h["retryAllowed"] is False
                  and h["collectionAuthorized"] is False and h["pageIndexesAttempted"]==[1,5,6],
                  "Draft source/access boundary mismatch")
    state.require([(x["id"],x["stage"],x["expenditure"],x["revenueMagnitude"],x["reportedNet"])
                    for x in d["totals"]]==[
        ("actual-2024-25","staff_reported_actual_not_audited",151319710,79199980,72119729),
        ("budget-2025-26","reported_prior_budget",147858000,84395400,63462600),
        ("projection-2025-26","staff_projection",148580000,84031000,64549000),
        ("draft-2026-27","staff_draft_not_adopted",158012700,91448600,66564100)],
        "Exact fiscal-stage totals required")
    state.require(len(d["changes"])==14 and len({x["id"] for x in d["changes"]})==14
                  and all(type(x["amount"]) is int for x in d["changes"]), "Draft change rows mismatch")
    p=d["recommendedReductionPackage"]
    state.require(p["stage"]=="staff_recommendation_not_authenticated_decision"
                  and p["discretionaryMagnitude"]==262000 and p["capitalTimingOperatingMagnitude"]==597700
                  and p["totalMagnitude"]==p["discretionaryMagnitude"]+p["capitalTimingOperatingMagnitude"]==859700
                  and p["includedInDisplayedDraft"] is None and p["verifiedRecurringSavings"] is None,
                  "Reduction overlap or stage mismatch")
    derive(d)
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-transit-draft-budget-v1","availableByDate":KNOWN,
          "sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,
          "derived":derive(d),"collectionAuthorized":False,"modelAdmissionAllowed":False,
          "realWorldActionAllowed":False,"actualLedgerPostings":[],"sourceContentPublicationAllowed":False}
    return {**body,"projectionId":state.identity(body)}
