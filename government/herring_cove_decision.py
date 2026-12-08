"""Source-linked decision gate using only the already reviewed tender archive.
No new publisher bytes, actual vote, funding, intervention or ledger posting.
"""
import json
from hashlib import sha256
from government import school_travel_procurement as archive

INDEX = "data/tenders/tender-index.json"
REVIEW = "data/tenders/publication-review.json"
SHARD = "data/tenders/tenders-026.json"
OBSERVATION = "tender-observation-cc598d14a22e1e38ef6d221f"
KNOWN = "2026-12-07"

def public_projection(root=archive.ROOT):
    need = archive.require
    raw = archive.read(root, INDEX, 65536)
    review = archive.read(root, REVIEW, 16384)
    need(sha256(raw).hexdigest() == archive.INDEX_SHA and
         sha256(review).hexdigest() == archive.REVIEW_SHA,
         "Exact previously reviewed archive required")
    index, accepted = json.loads(raw), json.loads(review)
    need(accepted["status"] == "accepted" and accepted["indexSha256"] == archive.INDEX_SHA and
         index["recordCount"] == 33670 and index["amountSemantics"]["currency"] is None and
         index["amountSemantics"]["aggregationAllowed"] is False and
         index["amountSemantics"]["paymentEvidence"] is False, "Tender interpretation boundary")
    meta = next(x for x in index["shards"] if x["path"] == "tenders-026.json")
    data = archive.read(root, SHARD, 1048576)
    need(len(data) == meta["bytes"] and sha256(data).hexdigest() == meta["sha256"],
         "Exact retained tender shard required")
    rows = json.loads(data)["records"]
    matches = [row for row in rows if row["tenderId"] == "HRM-2025-0472"]
    need(len(rows) == meta["records"] and len(matches) == 1, "Tender identity ambiguous")
    row = matches[0]
    need(row["id"] == OBSERVATION and row["sourceRowId"] == "row-ck6f.b3vt_tvve" and
         row["publisherEntityLabel"] == "Halifax Regional Municipality" and
         row["reportedAmount"] == "387740" and row["categories"] ==
         {"construction": "N", "goods": "N", "service": "Y"} and
         row["dateFields"] == {"awarded_date": "2026-02-04", "tender_close_date": "2026-01-23",
                               "tender_start_date": "2025-12-11"}, "Tender row mismatch")
    prior_path = "data/tenders/tenders-031.json"
    prior_meta = next(x for x in index["shards"] if x["path"] == "tenders-031.json")
    prior_data = archive.read(root, prior_path, 1048576)
    need(len(prior_data) == prior_meta["bytes"] and sha256(prior_data).hexdigest() ==
         prior_meta["sha256"] == "277a375adba7d5a1ed2a2082b858473e013173f3a086fa4f401f623678a67fef",
         "Exact retained southern design tender shard required")
    prior_rows = json.loads(prior_data)["records"]
    prior_matches = [x for x in prior_rows if x["tenderId"] == "HRM-2023-303"]
    need(len(prior_rows) == prior_meta["records"] and len(prior_matches) == 1, "Southern tender identity ambiguous")
    prior = prior_matches[0]
    need(prior["id"] == "tender-observation-dca010f4c09bdbc070a80758" and
         prior["sourceRowId"] == "row-hvmj.9wma.ragb" and
         prior["publisherEntityLabel"] == "Halifax Regional Municipality" and
         prior["reportedAmount"] == "451140.01" and
         prior["categories"] == {"construction": "N", "goods": "N", "service": "Y"} and
         prior["dateFields"] == {"awarded_date": "2023-10-30", "tender_close_date": "2023-09-20",
                                 "tender_start_date": "2023-08-21"}, "Southern design tender row mismatch")
    body = {
        "schemaVersion": "public-herring-cove-decision-v1",
        "classification": "retained_procurement_and_reported_proposal_not_authenticated_decision",
        "availableByDate": KNOWN, "meetingOn": "2026-12-08", "agendaItem": "15.1.1",
        "proposal": "Complete functional design and return with a phased plan addressing operational benefits, timing, funding and costs.",
        "reportedDecision": None, "currentAppropriation": None, "actualExpenditure": None,
        "outstandingCommitments": None, "constructionCost": None, "verifiedCashSavings": None,
        "measuredOutcome": None, "selectedOption": None,
        "actualLedgerPostings": [], "actualDecisionAuthenticated": False,
        "simulatedDecisionAdopted": False, "collectionAuthorized": False,
        "modelAdmissionAllowed": False, "realWorldActionAllowed": False,
        "newPublisherBytesRetained": False, "sourceContentPublicationAllowed": False,
        "archive": {"row": row, "indexSha256": archive.INDEX_SHA, "reviewSha256": archive.REVIEW_SHA,
                    "shardSha256": meta["sha256"], "shardPath": SHARD,
                    "capturedOn": index["capturedOn"], "attribution": index["attribution"],
                    "currency": None, "taxBasis": None, "paymentEvidence": False},
        "indexedResearchLead": {
            "preTenderEstimateDisplayed": "750000", "reportedAwardDisplayed": "387740",
            "currencyCode": None, "actualSavings": None, "originalBytesAuthenticated": False,
            "vendorSummaryTableConflict": True, "projectIdentifier": None,
            "limitations": "Indexed procurement report and portal only; project identifier, tax, scope and expenditure not authenticated."
        },
        "alternatives": [
            {"id": "defer", "label": "Defer construction commitments", "test": "Measure current congestion, safety, accessibility and the cost of delay."},
            {"id": "design", "label": "Design-only stage gate", "test": "Confirm existing design deliverables, remaining obligations and cost to complete before any construction commitment."},
            {"id": "phased", "label": "Phased construction", "test": "Compare phase-specific lifecycle cost, funding, person-throughput, safety and distributional effects against the same baseline."}
        ],
        "nextAction": "Authenticate the final Council resolution and staff report; reconcile project appropriation, actual spending and commitments before any funded recommendation.",
        "measurement": ["Directional traffic and transit counts at matched timepoints",
                        "Person-throughput, travel time and transit reliability",
                        "Exposure-adjusted collisions, walking and accessibility",
                        "Diverted traffic, construction disruption and matched independent holdout"],
        "sources": [
            {"label": "Reported Council agenda (secondary index)", "url": "https://civic-lens.ca/nova-scotia/halifax/halifax/meetings/2026-12-08-halifax-regional-council"},
            {"label": "Reviewed historical tender archive (publisher dataset)", "url": index["sourceURL"]},
            {"label": "Tender notice (indexed research lead)", "url": "https://halifax.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/da6ae81b-4d6a-4752-80ad-846107ae2311/"},
            {"label": "Procurement report (indexed research lead)", "url": "https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=5001#page=3"}
        ]
    }
    body["designHandoff"] = {
        "availableByDate": "2026-12-08",
        "classification": "retained_award_and_indexed_scope_leads_not_verified_deliverables",
        "priorAward": {"row": prior, "shardPath": prior_path, "shardSha256": prior_meta["sha256"]},
        "scopeLead": "Southern preliminary design, Glenora Avenue to Greystone Drive (indexed notice; original bytes not authenticated).",
        "currentScopeLead": "Corridor traffic assessment and capacity analysis (indexed notice).",
        "source": {"label": "2023 southern design tender (indexed notice)", "url": "https://halifax.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/8dc5eb6c-100e-456f-bfc2-ae3f5bc87077"},
        "acceptedDeliverables": None, "remainingDesignCost": None, "scopeOverlap": None,
        "combinedProjectCost": None, "availableFunding": None, "verifiedPayments": None,
        "aggregationAllowed": False, "originalBytesAuthenticated": False, "vendorSummaryTableConflict": True,
        "checks": [
            "Obtain the accepted northern and southern design deliverable and revision registers; identify remaining work by segment.",
            "Reconcile traffic assessment and design change orders; test overlap rather than assume duplication.",
            "Reconcile pooled CT220001 and dedicated CT190005/CT19005 project identifiers, authority, appropriation, payments and commitments.",
            "Withhold construction recommendation until remaining scope, funding, matched traffic outcomes and lifecycle costs are established."
        ]
    }
    return {**body, "projectionId": sha256(archive.canonical(body)).hexdigest()}
