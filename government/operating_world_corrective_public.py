"""Allowlisted scalar summary from the exact private corrective test; no raw record or policy adoption."""
import json
from government import city_state as state

PROJECTION = "0cdd8ab68559e8e108cc1bc0512240d748e1aa226abf8f9b9549052921bd2fe6"
RECORD = "975ee268bbc26ec86025b174d79e353c03f06c961c32d385653ee339ca1290ae"
PREDECESSOR = "bc71df245031402ec274624fe28bbde68a088480f668c7059144b026165c3601"
SETTLEMENT = "5b7686717256b1e0df887731b9d1612e9284b2202ff0ce675b83a190e5a47e8b"
MODES = ("realistic", "integrated")
CASES = ("no_action", "first_success", "second_success", "both_fail", "delayed_success")
# Exact native test log in production run 49201173339. Only aggregate synthetic scalars.
_BODY = "{\"schemaVersion\":\"public-corrective-recovery-test-v1\",\"classification\":\"bounded_derived_synthetic_test_summary_not_canonical_adoption\",\"availableByDate\":\"2026-12-14\",\"period\":7,\"evidenceCutoff\":\"2026-12-03\",\"recordId\":\"975ee268bbc26ec86025b174d79e353c03f06c961c32d385653ee339ca1290ae\",\"predecessorProjectionId\":\"bc71df245031402ec274624fe28bbde68a088480f668c7059144b026165c3601\",\"sourceCommit\":\"db72436dd45533988eb866145d681d25634308a1\",\"workflowRunId\":\"49201173339\",\"testJobId\":\"151358855521\",\"actualOutcomes\":null,\"worlds\":{\"realistic\":{\"selectedAttempts\":2,\"realizedCase\":\"second_success\",\"reserveBeforeCents\":10000000,\"cases\":[{\"case\":\"no_action\",\"attempts\":0,\"completed\":0,\"pending\":0,\"allocationCents\":0,\"reserveAfterCents\":10000000,\"completedAfterReassessment\":null,\"additionalReassessmentAllocationCents\":null},{\"case\":\"first_success\",\"attempts\":1,\"completed\":1,\"pending\":0,\"allocationCents\":2000000,\"reserveAfterCents\":8000000,\"completedAfterReassessment\":null,\"additionalReassessmentAllocationCents\":null},{\"case\":\"second_success\",\"attempts\":2,\"completed\":1,\"pending\":0,\"allocationCents\":4000000,\"reserveAfterCents\":6000000,\"completedAfterReassessment\":null,\"additionalReassessmentAllocationCents\":null},{\"case\":\"both_fail\",\"attempts\":2,\"completed\":0,\"pending\":0,\"allocationCents\":4000000,\"reserveAfterCents\":6000000,\"completedAfterReassessment\":null,\"additionalReassessmentAllocationCents\":null},{\"case\":\"delayed_success\",\"attempts\":1,\"completed\":0,\"pending\":1,\"allocationCents\":2000000,\"reserveAfterCents\":8000000,\"completedAfterReassessment\":1,\"additionalReassessmentAllocationCents\":0}]},\"integrated\":{\"selectedAttempts\":2,\"realizedCase\":\"second_success\",\"reserveBeforeCents\":10000000,\"cases\":[{\"case\":\"no_action\",\"attempts\":0,\"completed\":0,\"pending\":0,\"allocationCents\":0,\"reserveAfterCents\":10000000,\"completedAfterReassessment\":null,\"additionalReassessmentAllocationCents\":null},{\"case\":\"first_success\",\"attempts\":1,\"completed\":1,\"pending\":0,\"allocationCents\":2000000,\"reserveAfterCents\":8000000,\"completedAfterReassessment\":null,\"additionalReassessmentAllocationCents\":null},{\"case\":\"second_success\",\"attempts\":2,\"completed\":1,\"pending\":0,\"allocationCents\":4000000,\"reserveAfterCents\":6000000,\"completedAfterReassessment\":null,\"additionalReassessmentAllocationCents\":null},{\"case\":\"both_fail\",\"attempts\":2,\"completed\":0,\"pending\":0,\"allocationCents\":4000000,\"reserveAfterCents\":6000000,\"completedAfterReassessment\":null,\"additionalReassessmentAllocationCents\":null},{\"case\":\"delayed_success\",\"attempts\":1,\"completed\":0,\"pending\":1,\"allocationCents\":2000000,\"reserveAfterCents\":8000000,\"completedAfterReassessment\":1,\"additionalReassessmentAllocationCents\":0}]}},\"canonicalAdoption\":false,\"actualDecisionAdopted\":false,\"realWorldActionAllowed\":false,\"collectionAuthorized\":false,\"privateHistoryPublished\":false,\"rawReceiptPublished\":false,\"empiricalModelValidated\":false,\"scheduledCycleExecutionEstablished\":false,\"externalIndependentReviewClaimed\":false}"


def summary_from_record(record):
    p = record["proposal"]
    state.require(record["id"] == RECORD == state.identity(p)
                  and p["schemaVersion"] == "matched-corrective-recovery-v1"
                  and p["classification"] == "private_synthetic_corrective_alternative_not_new_period"
                  and p["period"] == 7 and p["cutoff"] == "2026-12-03"
                  and p["actualOutcomes"] is None and p["actualLedgerPostings"] == []
                  and p["simulatedDecisionAdopted"] is True
                  and all(p[k] is False for k in ("canonicalAdoption", "actualDecisionAdopted",
                          "realWorldActionAllowed", "collectionAuthorized", "publicationAllowed",
                          "empiricalModelValidated", "externalIndependentReviewClaimed",
                          "scheduledCycleExecutionEstablished"))
                  and set(p["worlds"]) == set(MODES), "Unsafe corrective record")
    worlds = {}
    for mode in MODES:
        w = p["worlds"][mode]
        state.require(w["mode"] == mode, "Incorrect corrective jurisdiction")
        rows = []
        for case in CASES:
            c = w["declared"]["0"][0] if case == "no_action" else w["cases"][case]
            s = c["schedule"]
            row = s["programs"]["planning"]
            f = c["followup"]
            state.require(s["actualLedgerPostings"] == [] and s["transferCents"] == 0,
                          "Corrective authority boundary")
            rows.append({"case": case, "attempts": row["attempts"], "completed": row["completed"],
                         "pending": row["pending"],
                         "allocationCents": sum(e["cents"] for e in s["additionalSimulatedLedger"]),
                         "reserveAfterCents": c["reserveAfterCents"],
                         "completedAfterReassessment": None if f is None else f["programs"]["planning"]["completed"],
                         "additionalReassessmentAllocationCents": None if f is None else f["newAllocationCents"]})
        worlds[mode] = {"selectedAttempts": w["selectedAttempts"], "realizedCase": w["realizedCase"],
                        "reserveBeforeCents": w["reserveBeforeCents"], "cases": rows}
    return worlds


def public_projection(coordinated):
    body = json.loads(_BODY)
    state.require(state.identity(body) == PROJECTION
                  and coordinated["projectionId"] == PREDECESSOR
                  and coordinated["period"] == body["period"]
                  and coordinated["summary"]["evidenceCutoff"] == body["evidenceCutoff"]
                  and coordinated["summary"]["reassessmentRecordId"] == SETTLEMENT,
                  "Exact corrective summary and settled predecessor required")
    return {**body, "projectionId": PROJECTION}
