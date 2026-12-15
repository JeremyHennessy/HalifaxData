"""Allowlisted synthetic aggregates from exact authenticated period-eight execution.
No private record, raw receipt, new policy, or durable hosted storage is published.
The historical seven-period projection remains unchanged.
"""
import json
from government import city_state as state
from government import operating_world_eighth_archive as eighth
from government import operating_world_corrective_public as corrective
from government import operating_world_progression_public as seven

PROJECTION = "3a4af48bc16c6b101f78c06b4377af670a15dae997efd715b83da74b3ccf59f8"
_BODY = "{\"actualLedgerPostings\":[],\"actualOutcomes\":null,\"availableByDate\":\"2026-12-14\",\"canonicalAdoption\":false,\"classification\":\"bounded_executed_synthetic_summary_not_canonical_admission\",\"collectionAuthorized\":false,\"correctiveProjectionId\":\"0cdd8ab68559e8e108cc1bc0512240d748e1aa226abf8f9b9549052921bd2fe6\",\"empiricalModelValidated\":false,\"period\":8,\"persistentHostedStorageEstablished\":false,\"previousResultId\":\"a69e9a3e4691b882a4c718d58743be2648a4785223f7b6fc17f9912e729e2261\",\"privateHistoryPublished\":false,\"rawReceiptPublished\":false,\"realWorldActionAllowed\":false,\"receiptSha256\":\"a14c29aab4b107ec0491e91cf1aea445aabb88ee9fa51e0c04a2d4b6e69643d9\",\"schemaVersion\":\"public-eighth-execution-summary-v1\",\"sourceResultId\":\"05c0b4c08211f545df688e7dece6e1b7c9fd9126d9e7de7313ad6120d6ecb34c\",\"window\":{\"calendar\":\"simulated_not_elapsed_real_time\",\"endExclusive\":\"2034-12-03\",\"startInclusive\":\"2033-12-03\"},\"worlds\":{\"integrated\":{\"budget\":{\"allocatedCents\":53650000,\"annualEnvelopeCents\":350000000,\"reservedCents\":162500000,\"unallocatedReservedCents\":108850000,\"unassignedCents\":187500000},\"housing\":{\"closing\":4,\"opening\":13,\"priorClosing\":3},\"programs\":{\"culture\":{\"allocatedCents\":3750000,\"completed\":23,\"unit\":\"accessible program sessions prepared\"},\"economy\":{\"allocatedCents\":2600000,\"completed\":11,\"unit\":\"business-support case reviews\"},\"environment\":{\"allocatedCents\":5100000,\"completed\":14,\"unit\":\"energy-efficiency screenings\"},\"mobility\":{\"allocatedCents\":0,\"completed\":0,\"unit\":\"corrected timepoint equivalents\"},\"planning\":{\"allocatedCents\":26000000,\"completed\":9,\"unit\":\"supported housing completions\"},\"procurement\":{\"allocatedCents\":2200000,\"completed\":10,\"unit\":\"procurement file assessments\"},\"safety\":{\"allocatedCents\":3600000,\"completed\":8,\"unit\":\"preparedness plan reviews\"},\"water\":{\"allocatedCents\":5400000,\"completed\":8,\"unit\":\"utility-coordination work packages\"},\"wellbeing\":{\"allocatedCents\":5000000,\"completed\":20,\"unit\":\"service-navigation packages\"},\"works\":{\"allocatedCents\":0,\"completed\":0,\"unit\":\"facility assessments\"}}},\"realistic\":{\"budget\":{\"allocatedCents\":53650000,\"annualEnvelopeCents\":350000000,\"reservedCents\":162500000,\"unallocatedReservedCents\":108850000,\"unassignedCents\":187500000},\"housing\":{\"closing\":4,\"opening\":13,\"priorClosing\":3},\"programs\":{\"culture\":{\"allocatedCents\":3750000,\"completed\":23,\"unit\":\"accessible program sessions prepared\"},\"economy\":{\"allocatedCents\":2600000,\"completed\":11,\"unit\":\"business-support case reviews\"},\"environment\":{\"allocatedCents\":5100000,\"completed\":14,\"unit\":\"energy-efficiency screenings\"},\"mobility\":{\"allocatedCents\":0,\"completed\":0,\"unit\":\"corrected timepoint equivalents\"},\"planning\":{\"allocatedCents\":26000000,\"completed\":9,\"unit\":\"supported housing completions\"},\"procurement\":{\"allocatedCents\":2200000,\"completed\":10,\"unit\":\"procurement file assessments\"},\"safety\":{\"allocatedCents\":3600000,\"completed\":8,\"unit\":\"preparedness plan reviews\"},\"water\":{\"allocatedCents\":5400000,\"completed\":8,\"unit\":\"utility-coordination work packages\"},\"wellbeing\":{\"allocatedCents\":5000000,\"completed\":20,\"unit\":\"service-navigation packages\"},\"works\":{\"allocatedCents\":0,\"completed\":0,\"unit\":\"facility assessments\"}}}}}"
MODES = ("realistic", "integrated")


def public_projection(progression, correction):
    b = json.loads(_BODY)
    state.require(state.identity(b) == PROJECTION
                  and b["sourceResultId"] == eighth.RESULT
                  and b["receiptSha256"] == eighth.RECEIPT_SHA256
                  and b["availableByDate"] == eighth.AVAILABLE
                  and progression["resultId"] == seven.RESULT == b["previousResultId"]
                  and correction["projectionId"] == corrective.PROJECTION == b["correctiveProjectionId"],
                  "Exact eighth summary and historical predecessors required")
    return {**b, "projectionId": PROJECTION}


def verify_archive_readback(candidate):
    """Bind the entire allowed public scalar subset to native reopened readback."""
    b = json.loads(_BODY)
    state.require(state.identity(b) == PROJECTION
                  and candidate["sourceResultId"] == b["sourceResultId"]
                  and candidate["receiptSha256"] == b["receiptSha256"]
                  and candidate["period"] == b["period"]
                  and candidate["availableByDate"] == b["availableByDate"]
                  and candidate["actualOutcomes"] is None
                  and candidate["actualLedgerPostings"] == []
                  and all(candidate[k] is False for k in ("collectionAuthorized",
                      "realWorldActionAllowed", "empiricalModelValidated",
                      "privateHistoryPublished", "publicAdmissionEstablished",
                      "persistentHostedStorageEstablished"))
                  and set(candidate["worlds"]) == set(MODES),
                  "Native eighth readback scope mismatch")
    for mode in MODES:
        w = candidate["worlds"][mode]
        state.require(w["window"] == b["window"]
                      and {k: w[k] for k in ("budget", "programs", "housing")} == b["worlds"][mode],
                      "Native eighth readback differs from public summary")
    return PROJECTION
