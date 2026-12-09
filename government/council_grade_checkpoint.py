"""Register qualified presentation context and access holds in offline check-ins.

No new observation, transport, parameter admission, government adoption or ledger
write follows from this registration. Preserve the prior checkpoint semantics
through the exact last archived operation.
"""
import json
from government import city_state as state, council_intelligence_leads, budget_direction_context
from government import adaptive_signal_context, council_decision_briefs, engagement_calendar
from government.statcan_journal import timestamp

# Conservative version boundary, one microsecond after actual receipt #32.
# This is a lower bound for the new checkpoint contract, not a claim that the
# software was deployed or a source observed at that instant.
REGISTER_NOT_BEFORE = "2026-12-04T00:23:09.799124+00:00"
SIGNAL_HOLD = "hrm-adaptive-signal-project-render"
ROBIE_HOLD = "hrm-robie-2025-staff-report-render"
REGISTERED_HOLD_IDS = frozenset((SIGNAL_HOLD, ROBIE_HOLD))
# Discovery commit time is a conservative lower bound for this additional
# checkpoint restriction, not a claim of source request time or deployment.
TRAFFIC_NOT_BEFORE = "2026-12-04T00:49:10+00:00"
TRAFFIC_HOLD = "ns-provincial-traffic-volume-render"
TRAFFIC_DISCOVERY = "government/research/20261204/traffic-section-discovery.json"
TRAFFIC_DISCOVERY_BLOB = "384eac962a73fe34b1b1698866014cea1ebeeb73"
# Conservative contract lower bound: start of December 4 review, not source access time.
FREEZE_NOT_BEFORE = "2026-12-04T10:46:10+00:00"
FREEZE_DISCOVERY = "government/research/20261204/development-freeze-regulatory-review.json"
FREEZE_DISCOVERY_BLOB = "5ce1c95956e3f2580a876b77178a9579a2b1071f"
FREEZE_HOLD_IDS = frozenset(("ns-development-freeze-order-page-render", "ns-development-freeze-gazette-page-render"))
# Conservative registration lower bound: start of this review, not an execution timestamp.
TRANSIT_DRAFT_NOT_BEFORE = "2026-12-04T10:52:58+00:00"
TRANSIT_DRAFT_HOLD = "hrm-transit-draft-2026-27-page-render"
# Preserve the last actual operation (#35); this is a contract boundary, not an access timestamp.
MILL_COVE_NOT_BEFORE = "2026-12-04T11:34:46.733442+00:00"
MILL_COVE_HOLD = "hrm-mill-cove-project-update-render"
# Both pending holds enter the same checkpoint contract after actual receipt #38.
# This is a conservative lower bound, not an access timestamp or deployment claim.
COUNCIL_DOCKET_NOT_BEFORE = "2026-12-04T15:21:23.564707+00:00"
COUNCIL_DOCKET_HOLD = "civic-lens-dec1-english-index-render"
# Preserve original operations made before the pending holds were registered.
UTILITY_NOTICE_NOT_BEFORE = "2026-12-04T15:21:23.564707+00:00"
UTILITY_NOTICE_HOLD = "halifax-water-kempt-dec3-render"
# Preserve the actual intervening operation #39; both pending holds enter together.
# This is a registration lower bound, not an access or deployment timestamp.
CAPITAL_PLAN_NOT_BEFORE = "2026-12-04T15:55:57.248855+00:00"
CAPITAL_PLAN_HOLD = "hrm-wrights-cove-capital-plan-render"
ROAD_ADVISORY_NOT_BEFORE = CAPITAL_PLAN_NOT_BEFORE
ROAD_ADVISORY_HOLD = "hrm-bayers-road-project-render"
# New hold registered only after the original canonical operation #40.
PROVINCIAL_ENGAGEMENT_NOT_BEFORE = "2026-12-04T16:39:05.012894+00:00"
PROVINCIAL_ENGAGEMENT_HOLD = "ns-2027-28-budget-engagement-report-render"
# Preserve intervening original operation #43. Conservative registration lower bound,
# not source access or deployment time; move only with actual receipt reconciliation.
FINAL_BUDGET_NOT_BEFORE = "2026-12-04T18:50:47.128907+00:00"
FINAL_BUDGET_HOLD = "hrm-final-2026-27-budget-render"
FINAL_BUDGET_URL = "https://www.halifax.ca/sites/default/files/documents/city-hall/budget-finances/2026-27-budget-and-business-plan_web_final_0.pdf"
# Preserve original operation #44; contract boundary, not request/deployment time.
SCHOOL_TRAVEL_NOT_BEFORE = "2026-12-04T19:52:56.046664+00:00"
SCHOOL_TRAVEL_HOLD = "hrm-school-travel-council-document-render"
# Lower bound is the previous research review intake, not the access or deployment time.
FISCAL_SAFETY_REVIEW_NOT_BEFORE = "2026-12-04T20:19:51+00:00"
FISCAL_SAFETY_HOLDS = {"hrm-final-2025-26-budget-render":"https://www.halifax.ca/sites/default/files/documents/city-hall/budget-finances/final-2025-26-budget-business-plan.pdf","hrm-2024-road-safety-report-render":"https://cdn.halifax.ca/sites/default/files/documents/transportation/streets-sidewalks/2024-road-safety-annual-report-full-combined-report.pdf"}
FISCAL_SAFETY_RECORDED_EVIDENCE = "e95d184 checkpoint: renderer error; no HTTP status or bytes. No retry."
# Conservative registration boundary after the original #45 and prior recorded review;
# not the source request time or deployment time.
HYDROGEN_REPORT_NOT_BEFORE = "2026-12-05T01:48:49+00:00"
HYDROGEN_REPORT_HOLD = "hrm-hydrogen-transit-staff-report-page-render"
HYDROGEN_REPORT_URL = "https://cdn.halifax.ca/sites/default/files/documents/city-hall/standing-committees/250521afsc1314.pdf"
HYDROGEN_REPORT_RECORDED_EVIDENCE = "PR212 comment 7428720342; text rendered; page image unavailable; no HTTP status or original bytes."
# Conservative registration boundary after #64, not request or deployment time.
HERRING_COVE_HOLDS_NOT_BEFORE = "2026-12-08T23:46:57+00:00"
HERRING_COVE_HOLDS = {row["id"]: row for row in [{"collectionAuthorized":False,"httpStatus":None,"id":"hrm-2025-26-q2-capital-report-render","observedOn":"2026-12-08","recordedEvidence":"PR236 comment 7520618373; renderer error; no HTTP status or bytes. No retry.","result":"research_renderer_unavailable","retryAllowed":False,"sourceBytesRetained":False,"url":"https://cdn.halifax.ca/sites/default/files/documents/city-hall/boards-committees-commissions/251125afsc1326.pdf"},{"collectionAuthorized":False,"httpStatus":None,"id":"hrm-final-2025-26-capital-plan-render","observedOn":"2026-12-08","recordedEvidence":"PR236 comment 7533620798; renderer error; no HTTP status or bytes. No retry.","result":"research_renderer_unavailable","retryAllowed":False,"sourceBytesRetained":False,"url":"https://cdn.halifax.ca/sites/default/files/documents/city-hall/budget-finances/2025-26-capital-plan.pdf"},{"collectionAuthorized":False,"httpStatus":None,"id":"hrm-2021-05-18-council-minutes-render","observedOn":"2026-12-08","recordedEvidence":"2026-12-08 continuation; renderer error; no HTTP status or bytes. No retry.","result":"research_renderer_unavailable","retryAllowed":False,"sourceBytesRetained":False,"url":"https://www.halifax.ca/sites/default/files/documents/city-hall/regional-council/210518rc-mins.pdf"}]}
# Registration boundary after retained operation #64; not source request time.
CORRIDOR_RESEARCH_HOLDS_NOT_BEFORE = "2026-12-09T04:46:10+00:00"
CORRIDOR_RESEARCH_HOLDS = {row["id"]: row for row in [{"collectionAuthorized":False,"httpStatus":None,"id":"hrm-herring-cove-crosswalk-notice-render","observedOn":"2026-12-08","recordedEvidence":"PR236 comment 7536357257; renderer error; no HTTP status or bytes. No retry.","result":"research_renderer_unavailable","retryAllowed":False,"sourceBytesRetained":False,"url":"https://www.halifax.ca/home/news/crosswalk-safety-improvements-coming-herring-cove-road"},{"collectionAuthorized":False,"httpStatus":None,"id":"haligonia-crosswalk-index-render","observedOn":"2026-12-08","recordedEvidence":"PR236 comment 7536357257; renderer error; no HTTP status or bytes. No retry.","result":"research_renderer_unavailable","retryAllowed":False,"sourceBytesRetained":False,"url":"https://haligonia.ca/tag/crosswalk/"},{"collectionAuthorized":False,"httpStatus":None,"id":"hrm-cowie-hill-traffic-study-page-render","observedOn":"2026-12-08","recordedEvidence":"PR236 comment 7537434628; text rendered; pages 8/9 unavailable; no HTTP status or bytes. No retry.","result":"research_renderer_unavailable","retryAllowed":False,"sourceBytesRetained":False,"url":"https://www.halifax.ca/sites/default/files/documents/business/planning-development/2023-00851-traffic-impact-study-dec23_0.pdf"}]}
CONTEXTS = (
    ("council-leads", council_intelligence_leads, "collectionAuthorized"),
    ("budget-direction", budget_direction_context, "collectionAuthorized"),
    ("adaptive-signal", adaptive_signal_context, "collectionAuthorized"),
    ("decision-briefs", council_decision_briefs, "sourceCollectionAuthorized"),
    ("engagement-calendar", engagement_calendar, "sourceCollectionAuthorized"),
)

def stable_components(root, observed_at):
    observed = timestamp(observed_at)
    if observed < timestamp(REGISTER_NOT_BEFORE):
        return {}
    components = {}
    for key, module, collection_flag in CONTEXTS:
        projection = module.public_projection(root)
        state.require(projection["availableByDate"] <= observed.date().isoformat()
                      and projection[collection_flag] is False
                      and projection["modelAdmissionAllowed"] is False
                      and projection["realWorldActionAllowed"] is False
                      and projection.get("actualLedgerPostings", []) == [],
                      "Council-grade context boundary mismatch")
        identity = projection["projectionId"]
        state.require(identity == state.identity({k:v for k,v in projection.items() if k != "projectionId"})
                      and projection["sourceGitBlob"] == module.BLOB,
                      "Council-grade context identity mismatch")
        components["council-grade:" + key] = identity
    return components

def verify_restrictions(root, rows):
    """Bind the two added exact-URL restrictions to the existing frozen observations."""
    signal, _ = adaptive_signal_context.transcription(root)
    briefs, _ = council_decision_briefs.transcription(root)
    sources = {SIGNAL_HOLD:signal["accessObservation"],
               ROBIE_HOLD:next(h for h in briefs["holds"] if h["result"] == "research_renderer_unavailable")}
    for key, source in sources.items():
        matches = [row for row in rows if row["id"] == key]
        state.require(len(matches) == 1, "Missing or duplicate council-grade restriction")
        row = matches[0]
        state.require(all(row[k] == source[k] for k in ("url","observedOn","result","httpStatus","retryAllowed"))
                      and row["retryAllowed"] is False and row["httpStatus"] is None
                      and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False,
                      "Council-grade restriction must remain held")
    # Bind the new no-retry URL to its exact retained discovery record.
    from government import population_evidence
    raw = population_evidence.read(root, TRAFFIC_DISCOVERY, 16384)
    state.require(state.git_blob_hash(raw) == TRAFFIC_DISCOVERY_BLOB,
                  "Traffic discovery identity mismatch")
    discovery = json.loads(raw)
    source = discovery["accessObservation"]
    matches = [row for row in rows if row["id"] == TRAFFIC_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate traffic restriction")
    row = matches[0]
    state.require(row["observedOn"] == discovery["observedOnUTC"]
                  and all(row[k] == source[k] for k in ("url", "result", "httpStatus", "retryAllowed", "sourceBytesRetained", "collectionAuthorized"))
                  and row["retryAllowed"] is False and row["httpStatus"] is None
                  and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False
                  and source["sourceRowsRetained"] == 0 and discovery["modelAdmissionAllowed"] is False
                  and discovery["realWorldActionAllowed"] is False,
                  "Traffic restriction must remain held")
    raw = population_evidence.read(root, FREEZE_DISCOVERY, 16384)
    state.require(state.git_blob_hash(raw) == FREEZE_DISCOVERY_BLOB,
                  "Regulatory review identity mismatch")
    review = json.loads(raw)
    state.require(review["classification"] == "primary_document_text_review_not_byte_qualified"
                  and review["originalSourceBytesRetained"] is False
                  and review["publicationAllowed"] is False
                  and review["modelAdmissionAllowed"] is False
                  and review["collectionAuthorized"] is False
                  and review["actualLedgerPostings"] == [], "Regulatory review boundary mismatch")
    observations = review["accessObservations"]
    state.require(len(observations) == len(FREEZE_HOLD_IDS)
                  and {x["id"] for x in observations} == FREEZE_HOLD_IDS,
                  "Regulatory review hold identity mismatch")
    for source in observations:
        matches = [row for row in rows if row["id"] == source["id"]]
        state.require(len(matches) == 1, "Missing or duplicate regulatory restriction")
        row = matches[0]
        state.require(all(row[k] == source[k] for k in source)
                      and row["retryAllowed"] is False and row["httpStatus"] is None
                      and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False,
                      "Regulatory restriction must remain held")
    from government import transit_draft_budget
    draft, _ = transit_draft_budget.transcription(root)
    source = draft["accessObservation"]
    matches = [row for row in rows if row["id"] == TRANSIT_DRAFT_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate draft transit restriction")
    row = matches[0]
    state.require(all(row[k] == source[k] for k in ("id","url","result","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized"))
                  and row["retryAllowed"] is False and row["httpStatus"] is None
                  and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False,
                  "Draft transit restriction must remain held")
    from government import mill_cove_context
    mill, _ = mill_cove_context.transcription(root)
    source = mill["accessObservation"]
    matches = [row for row in rows if row["id"] == MILL_COVE_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate Mill Cove restriction")
    row = matches[0]
    state.require(all(row[k] == source[k] for k in ("id","url","result","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized"))
                  and row["retryAllowed"] is False and row["httpStatus"] is None
                  and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False,
                  "Mill Cove restriction must remain held")
    from government import council_capital_docket
    docket, _ = council_capital_docket.transcription(root)
    source = docket["accessObservation"]
    matches = [row for row in rows if row["id"] == COUNCIL_DOCKET_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate council docket restriction")
    row = matches[0]
    state.require(all(row[k] == source[k] for k in ("id","url","result","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized"))
                  and row["retryAllowed"] is False and row["httpStatus"] is None
                  and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False,
                  "Council docket restriction must remain held")
    from government import utility_traffic_notices
    notices, _ = utility_traffic_notices.transcription(root)
    source = notices["accessObservation"]
    matches = [row for row in rows if row["id"] == UTILITY_NOTICE_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate utility notice restriction")
    row = matches[0]
    state.require(all(row[k] == source[k] for k in ("id","url","result","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized"))
                  and row["retryAllowed"] is False and row["httpStatus"] is None
                  and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False,
                  "Utility notice restriction must remain held")
    from government import budget_calendar_context
    calendar, _ = budget_calendar_context.transcription(root)
    source = calendar["accessObservation"]
    matches = [row for row in rows if row["id"] == CAPITAL_PLAN_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate capital plan restriction")
    row = matches[0]
    state.require(all(row[k] == source[k] for k in ("id","url","result","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized"))
                  and row["retryAllowed"] is False and row["httpStatus"] is None
                  and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False,
                  "Capital plan restriction must remain held")
    from government import municipal_road_advisory
    road, _ = municipal_road_advisory.transcription(root)
    source = road["accessObservation"]
    matches = [row for row in rows if row["id"] == ROAD_ADVISORY_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate road advisory restriction")
    row = matches[0]
    state.require(all(row[k] == source[k] for k in ("id","url","result","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized")), "Road advisory restriction must remain held")
    from government import provincial_budget_engagement
    engagement, _ = provincial_budget_engagement.transcription(root)
    source = engagement["accessObservation"]
    matches = [row for row in rows if row["id"] == PROVINCIAL_ENGAGEMENT_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate provincial engagement restriction")
    row = matches[0]
    state.require(all(row[k] == source[k] for k in ("id","url","result","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized"))
                  and row["retryAllowed"] is False and row["httpStatus"] is None
                  and row["sourceBytesRetained"] is False and row["collectionAuthorized"] is False,
                  "Provincial engagement restriction must remain held")
    matches = [row for row in rows if row["id"] == FINAL_BUDGET_HOLD]
    state.require(len(matches) == 1, "Missing or duplicate final budget restriction")
    state.require(matches[0] == {"id":FINAL_BUDGET_HOLD,"url":FINAL_BUDGET_URL,"result":"research_renderer_unavailable","recordedEvidence":"Direct public research open failed; no HTTP status or PDF bytes. No retry.","observedOn":"2026-12-04","httpStatus":None,"sourceBytesRetained":False,"retryAllowed":False,"collectionAuthorized":False}, "Final budget restriction must remain held")
    from government import school_travel_context
    school,_=school_travel_context.transcription(root)
    source=school["pendingNoRetryObservation"]
    matches=[row for row in rows if row["id"]==SCHOOL_TRAVEL_HOLD]
    state.require(len(matches)==1,"Missing or duplicate school-travel restriction")
    state.require(all(matches[0][k]==source[k] for k in ("id","url","result","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized")) and matches[0]["recordedEvidence"]=="PR209 comment 7422240846; renderer error, no HTTP status or bytes. No retry." and matches[0]["retryAllowed"] is False,"School-travel restriction must remain held")
    for ident,url in FISCAL_SAFETY_HOLDS.items():
        matches=[row for row in rows if row["id"]==ident]
        state.require(len(matches)==1,"Missing or duplicate fiscal/safety restriction")
        state.require(matches[0]=={"id":ident,"url":url,"result":"research_renderer_unavailable","recordedEvidence":FISCAL_SAFETY_RECORDED_EVIDENCE,"observedOn":"2026-12-04","httpStatus":None,"sourceBytesRetained":False,"retryAllowed":False,"collectionAuthorized":False},"Fiscal/safety restriction must remain held")
    matches=[row for row in rows if row["id"]==HYDROGEN_REPORT_HOLD]
    state.require(len(matches)==1,"Missing or duplicate hydrogen demonstration restriction")
    state.require(matches[0]=={"id":HYDROGEN_REPORT_HOLD,"url":HYDROGEN_REPORT_URL,"result":"research_renderer_unavailable","recordedEvidence":HYDROGEN_REPORT_RECORDED_EVIDENCE,"observedOn":"2026-12-05","httpStatus":None,"sourceBytesRetained":False,"retryAllowed":False,"collectionAuthorized":False},"Hydrogen demonstration restriction must remain held")
    for ident, expected in HERRING_COVE_HOLDS.items():
        matches = [row for row in rows if row["id"] == ident]
        state.require(len(matches) == 1, "Missing or duplicate Herring Cove research restriction")
        state.require(matches[0] == expected, "Herring Cove research restriction must remain held")
    for ident, expected in CORRIDOR_RESEARCH_HOLDS.items():
        matches = [row for row in rows if row["id"] == ident]
        state.require(len(matches) == 1, "Missing or duplicate corridor research restriction")
        state.require(matches[0] == expected, "Corridor research restriction must remain held")
    return rows

def restrictions_at(rows, observed_at):
    observed = timestamp(observed_at)
    cutoff = observed.date().isoformat()
    registered = observed >= timestamp(REGISTER_NOT_BEFORE)
    return [row for row in rows if row["observedOn"] <= cutoff
            and (registered or row["id"] not in REGISTERED_HOLD_IDS)
            and (row["id"] != TRAFFIC_HOLD or observed >= timestamp(TRAFFIC_NOT_BEFORE))
            and (row["id"] not in FREEZE_HOLD_IDS or observed >= timestamp(FREEZE_NOT_BEFORE))
            and (row["id"] != TRANSIT_DRAFT_HOLD or observed >= timestamp(TRANSIT_DRAFT_NOT_BEFORE))
            and (row["id"] != MILL_COVE_HOLD or observed >= timestamp(MILL_COVE_NOT_BEFORE))
            and (row["id"] != COUNCIL_DOCKET_HOLD or observed >= timestamp(COUNCIL_DOCKET_NOT_BEFORE))
            and (row["id"] != UTILITY_NOTICE_HOLD or observed >= timestamp(UTILITY_NOTICE_NOT_BEFORE))
            and (row["id"] != CAPITAL_PLAN_HOLD or observed >= timestamp(CAPITAL_PLAN_NOT_BEFORE))
            and (row["id"] != ROAD_ADVISORY_HOLD or observed >= timestamp(ROAD_ADVISORY_NOT_BEFORE))
            and (row["id"] != PROVINCIAL_ENGAGEMENT_HOLD or observed >= timestamp(PROVINCIAL_ENGAGEMENT_NOT_BEFORE))
            and (row["id"] != FINAL_BUDGET_HOLD or observed >= timestamp(FINAL_BUDGET_NOT_BEFORE))
            and (row["id"] != SCHOOL_TRAVEL_HOLD or observed >= timestamp(SCHOOL_TRAVEL_NOT_BEFORE))
            and (row["id"] not in FISCAL_SAFETY_HOLDS or observed >= timestamp(FISCAL_SAFETY_REVIEW_NOT_BEFORE))
            and (row["id"] != HYDROGEN_REPORT_HOLD or observed >= timestamp(HYDROGEN_REPORT_NOT_BEFORE))
            and (row["id"] not in HERRING_COVE_HOLDS or observed >= timestamp(HERRING_COVE_HOLDS_NOT_BEFORE))
            and (row["id"] not in CORRIDOR_RESEARCH_HOLDS or observed >= timestamp(CORRIDOR_RESEARCH_HOLDS_NOT_BEFORE))]
