"""Offline fictional deliberation, never independent review or legal adoption."""
import json
from government import city_state as state, council

REVIEW = "simulated-council-review-v1"
BALLOT = "simulated-council-ballot-v1"
ROLES = ("legal", "finance", "science", "audit")
OPINIONS = ("not_reviewed", "no_concern_assumed", "concern_assumed")
VOTES = ("yes", "no", "abstain", "absent")

def frozen(body):
    body = json.loads(state.canonical(body))
    return {"id": state.identity(body), "proposal": body}

def common(wrapper, parent, version, root):
    s = state.verify_snapshot(wrapper)
    state.require(isinstance(parent, dict) and set(parent) == {"id", "proposal"}, "Exact parent required")
    p = parent["proposal"]
    state.require(p["schemaVersion"] == version and p["snapshotId"] == wrapper["id"], "Wrong parent stage or snapshot")
    state.require(parent == state.rebuild_proposal(wrapper, p, root=root), "Parent cannot be reproduced")
    return {"snapshotId": wrapper["id"], "cutoff": s["cutoff"], "mode": p["mode"],
            "classification": "fictional_deliberation_not_actual_government",
            "independentReview": {role: "not_completed" for role in ROLES},
            "selectedAlternative": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "decision": {"status": "blocked_pending_actual_review_and_authority"}}

def review(wrapper, *, portfolio, opinions, root=state.ROOT):
    body = common(wrapper, portfolio, council.VERSION, root)
    state.require(isinstance(opinions, dict) and set(opinions) == set(ROLES), "Explicit fictional opinion for each role required")
    state.require(all(v in OPINIONS for v in opinions.values()), "Unknown fictional opinion")
    fits = portfolio["proposal"]["budgetCheck"]["fitsAssumedEnvelope"]
    ready = fits and all(v == "no_concern_assumed" for v in opinions.values())
    body.update(schemaVersion=REVIEW,
                assumptions={"portfolio": portfolio, "opinions": opinions},
                simulation={"fitsAssumedEnvelope": fits, "fictionalReviewClear": ready,
                            "status": "eligible_for_fictional_recommendation" if ready else "fictional_review_blocked",
                            "reviewerIdentityVerified": False})
    return frozen(body)

def ballot(wrapper, *, review_record, votes, root=state.ROOT):
    body = common(wrapper, review_record, REVIEW, root)
    state.require(isinstance(votes, list) and 3 <= len(votes) <= 25, "Declare 3–25 fictional seat votes")
    state.require(all(v in VOTES for v in votes), "Unknown fictional vote")
    counts = {v: votes.count(v) for v in VOTES}
    # An explicitly invented procedure; not the HRM Charter or actual Council rules.
    seats = len(votes)
    threshold = seats // 2 + 1
    present = seats - counts["absent"]
    quorum = present >= threshold
    majority = counts["yes"] >= threshold
    clear = review_record["proposal"]["simulation"]["fictionalReviewClear"]
    recommended = clear and quorum and majority
    body.update(schemaVersion=BALLOT,
                assumptions={"reviewRecord": review_record, "votes": votes,
                             "rule": "fictional_majority_of_all_seats_for_quorum_and_passage"},
                simulation={"seats": seats, "counts": counts, "present": present,
                            "required": threshold, "quorum": quorum, "majority": majority,
                            "fictionalReviewClear": clear, "recommendedForSimulationOnly": recommended,
                            "status": "fictional_recommendation" if recommended else "fictional_recommendation_blocked",
                            "isActualCouncilVote": False})
    return frozen(body)

def rebuild(wrapper, p, *, root=state.ROOT):
    a = p["assumptions"]
    if p["schemaVersion"] == REVIEW:
        return review(wrapper, portfolio=a["portfolio"], opinions=a["opinions"], root=root)
    if p["schemaVersion"] == BALLOT:
        return ballot(wrapper, review_record=a["reviewRecord"], votes=a["votes"], root=root)
    raise ValueError("Unknown fictional deliberation version")

def require_prior_records(p, prior):
    if p["schemaVersion"] in (REVIEW, BALLOT):
        key = "portfolio" if p["schemaVersion"] == REVIEW else "reviewRecord"
        obj = p["assumptions"][key]
        state.require(prior.get(obj["id"]) == obj, "Exact prior deliberation stage must already be stored")
