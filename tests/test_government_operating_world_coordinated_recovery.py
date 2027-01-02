"""Private exact retained-state schedule and settlement registration."""
import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state
from government import operating_world_linked_recovery as restore
from government import operating_world_service_recovery as recovery
from government import operating_world_coordinated_recovery as coordinated
from government import operating_world_corrective_recovery as corrective


class PersistentCoordinatedRecovery(unittest.TestCase):
    def test_append_reopen_resume_and_reject_unanchored_settlement(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.sqlite"
            db = state.connect(path)
            try:
                restore.restore(db, include_progression=True)
                retained = recovery.execute(db)["record"]
                prefix = restore.rows(db)
                import json
                wrapper = json.loads(db.execute("SELECT body FROM records WHERE record_id=?",
                    (retained["proposal"]["snapshotId"],)).fetchone()[0])
                first = coordinated.build_schedule(wrapper, coordinated.fixtures_from_recovery(retained))
                later = coordinated.build_reassessment(wrapper, first)
                with self.assertRaisesRegex(ValueError, "Previous coordinated schedule not yet stored"):
                    state.append(db, "proposal", later)
                self.assertEqual(restore.rows(db), prefix)
                candidate = corrective.build(wrapper, retained["proposal"]["assumptions"]["baseline"], later)
                with self.assertRaisesRegex(ValueError, "Exact stored corrective predecessors required"):
                    state.append(db, "proposal", candidate)
                self.assertEqual(restore.rows(db), prefix)
                self.assertTrue(state.append(db, "proposal", first)["created"])
                for mode in coordinated.MODES:
                    w = first["proposal"]["worlds"][mode]
                    self.assertEqual(w["selectedPolicy"], "isolate")
                    prior = w["checkpoint"]["body"]["prior"]
                    self.assertEqual(prior["programs"]["culture"]["pending"], 1)
                    self.assertEqual(prior["programs"]["culture"]["completed"], 0)
                    self.assertEqual(prior["simulatedBudget"]["annualEnvelopeCents"], 350000000)
                    self.assertEqual(prior["actualLedgerPostings"], [])
                before = restore.rows(db)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(restore.rows(db), before)
                result = coordinated.execute(db)
                self.assertEqual(result["created"], [False, True])
                self.assertEqual(result["schedule"], first)
                self.assertEqual(result["reassessment"], later)
                self.assertEqual(restore.rows(db)[:-1], before)
                for mode in coordinated.MODES:
                    prior = first["proposal"]["worlds"][mode]["checkpoint"]["body"]["prior"]
                    after = later["proposal"]["worlds"][mode]
                    self.assertEqual(after["programs"]["culture"]["completed"], 1)
                    self.assertEqual(after["pendingBeyondHorizon"], [])
                    self.assertEqual(after["simulatedBudget"], prior["simulatedBudget"])
                    self.assertEqual(after["newAllocationCents"], 0)
                    self.assertEqual(after["newSimulatedLedger"], [])
                forged = copy.deepcopy(later)
                forged["proposal"]["actualDecisionAdopted"] = True
                forged["id"] = state.identity(forged["proposal"])
                with self.assertRaisesRegex(ValueError, "Proposal integrity mismatch"):
                    state.append(db, "proposal", forged)
                complete = restore.rows(db)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), result["history"])
                self.assertEqual(coordinated.execute(db)["created"], [False, False])
                self.assertEqual(restore.rows(db), complete)
                self.assertEqual(complete[:len(prefix)], prefix)
                self._verify_bounded_receipt(retained, first, later, result["history"])
                decision = corrective.execute(db)
                self.assertTrue(decision["created"])
                self.assertEqual(decision["record"], candidate)
                self.assertEqual(restore.rows(db)[:-1], complete)
                for mode in corrective.MODES:
                    w = decision["record"]["proposal"]["worlds"][mode]
                    self.assertEqual(w["selectedAttempts"], 2)
                    for name, expected in (("first_success",(1,1,0,2000000)),("second_success",(2,1,0,4000000)),
                                           ("both_fail",(2,0,0,4000000)),("delayed_success",(1,0,1,2000000))):
                        c = w["cases"][name]
                        r = c["schedule"]
                        p = r["programs"]["planning"]
                        cents = sum(e["cents"] for e in r["additionalSimulatedLedger"])
                        self.assertEqual((p["attempts"],p["completed"],p["pending"],cents), expected)
                        self.assertEqual(c["reserveAfterCents"],10000000-cents)
                        self.assertEqual(r["simulatedBudget"]["allocatedCents"],89350000+cents)
                        self.assertEqual(r["actualLedgerPostings"],[])
                        if name == "delayed_success":
                            self.assertEqual(c["followup"]["programs"]["planning"]["completed"],1)
                            self.assertEqual(c["followup"]["newAllocationCents"],0)
                    self.assertFalse(decision["record"]["proposal"]["canonicalAdoption"])
                from government import operating_world_corrective_public as public
                from government import operating_world_coordinated_public as coordinated_public
                projection = public.public_projection(coordinated_public.public_projection(
                    {"resultId":"31feb96109e0cd31ed03dc530f3f15fdaac4345f5c24abd238a21b5025193807",
                     "period":7, "evidenceCutoff":"2026-12-03"}))
                self.assertEqual(public.summary_from_record(decision["record"]),projection["worlds"])
                bad = copy.deepcopy(decision["record"])
                bad["proposal"]["canonicalAdoption"] = True
                bad["id"] = state.identity(bad["proposal"])
                with self.assertRaisesRegex(ValueError,"Unsafe corrective record"):
                    public.summary_from_record(bad)
                final_rows = restore.rows(db)
                forged = copy.deepcopy(candidate)
                forged["proposal"]["actualDecisionAdopted"] = True
                forged["id"] = state.identity(forged["proposal"])
                with self.assertRaisesRegex(ValueError, "Proposal integrity mismatch"):
                    state.append(db, "proposal", forged)
                self.assertEqual(restore.rows(db), final_rows)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db),decision["history"])
                self.assertFalse(corrective.execute(db)["created"])
                self.assertEqual(restore.rows(db),final_rows)
                print("CORRECTIVE_NATIVE_TEST_PASSED", decision["record"]["id"], flush=True)
                from government import operating_world_paired_progression as progression
                baseline = decision["record"]["proposal"]["assumptions"]["baseline"]
                corrected = progression.parent_info(baseline, corrective=decision["record"])
                stale = progression.parent_info(baseline)
                self.assertNotEqual(corrected, stale)
                for mode in corrective.MODES:
                    row = corrected["correctiveCarryforward"]["worlds"][mode]
                    self.assertEqual(row["correctiveAllocationCents"], 4000000)
                    self.assertEqual(row["correctedBudget"]["allocatedCents"], 93350000)
                    self.assertEqual(corrected["worlds"][mode]["closingState"], row["correctedClosingState"])
                    self.assertEqual(row["correctedClosingState"]["core"]["housingEligible"],
                                     row["settledClosingState"]["core"]["housingEligible"] - 1)
                with self.assertRaisesRegex(ValueError, "Correction must be known"):
                    progression.evaluate(wrapper, parent=corrected,
                        agenda=baseline["proposal"]["assumptions"]["agenda"], period=8)
                # Preserve the already-qualified corrective prefix for a real
                # recovery test without another expensive full-history replay.
                archive_path = Path(tmp) / "archive-recovery.sqlite"
                archive_db = state.connect(archive_path)
                try:
                    db.backup(archive_db)
                finally:
                    archive_db.close()
                next_period = progression.execute(db, expected_parent=corrective.PAIR,
                                                   period=8, cutoff="2026-12-14")
                self.assertTrue(next_period["created"])
                p8 = next_period["record"]["proposal"]
                self.assertEqual(p8["assumptions"]["parent"], corrected)
                for mode in corrective.MODES:
                    q8 = p8["worlds"][mode]["proposal"]
                    self.assertEqual(q8["priorClosingState"], corrected["worlds"][mode]["closingState"])
                    self.assertEqual(q8["actualLedgerPostings"], [])
                    self.assertEqual(sum(x["cents"] for x in q8["simulatedLedger"]),
                                     q8["simulatedBudget"]["allocatedCents"])
                self.assertEqual(restore.rows(db)[:len(final_rows)], final_rows)
                retained_rows = restore.rows(db)
                prior = {rid: json.loads(raw) for kind, rid, raw in retained_rows if kind == "proposal"}
                forged = copy.deepcopy(p8)
                forged["assumptions"]["parent"] = stale
                with self.assertRaisesRegex(ValueError, "Exact retained matched predecessor"):
                    progression.require_prior_records(forged, prior)
                db.close()
                db = state.connect(path)
                self.assertEqual(state.check_history(db), next_period["history"])
                self.assertFalse(progression.execute(db, expected_parent=corrective.PAIR,
                    period=8, cutoff="2026-12-14")["created"])
                self.assertEqual(restore.rows(db), retained_rows)
                # The native history must reproduce the independently retained original
                # execution receipt exactly, not merely its terminal pair identity.
                from government import operating_world_eighth_archive as eighth
                prior_rows = [(kind, json.loads(raw)) for kind, _, raw in final_rows]
                added_rows = [(kind, json.loads(raw)) for kind, _, raw in retained_rows[len(final_rows):]]
                receipt = eighth.authenticate_records(prior_rows, added_rows)
                self.assertEqual(receipt["pairId"], next_period["record"]["id"])
                self.assertEqual(receipt["privateRecordCount"], 23)
                self.assertEqual(receipt["actualLedgerPostings"], [])
                with self.assertRaises(ValueError):
                    eighth.authenticate_records(prior_rows[:-1], added_rows)
                # Exercise the actual recovery entrypoint, including full
                # unmocked reconstruction from the exact original receipt.
                # The earlier independently executed native rows are the oracle.
                admitted = eighth.recover_path(archive_path)
                self.assertEqual(admitted["addedRecordCount"], 3)
                self.assertEqual(admitted["historicalPeriodsPerMode"], 8)
                self.assertTrue(admitted["databaseReopenedVerified"])
                self.assertTrue(admitted["databaseIntegrityVerified"])
                self.assertTrue(admitted["exclusiveCliLockUsed"])
                self.assertEqual(admitted["resultId"], eighth.RESULT)
                self.assertFalse(admitted["privateHistoryPublished"])
                self.assertEqual(admitted["actualLedgerPostings"], [])
                # Duplicate retry of the same exact authenticated records is
                # checked without a second expensive native reconstruction.
                from unittest.mock import patch
                with patch.object(eighth, "canonical_records",
                                  return_value=(prior_rows + added_rows, receipt)):
                    archive_db = state.connect(archive_path)
                    try:
                        before_restore = state.check_history(archive_db)
                        self.assertEqual(eighth.restore(archive_db)["addedRecordCount"], 0)
                        self.assertEqual(state.check_history(archive_db), before_restore)
                        self.assertEqual(restore.rows(archive_db), retained_rows)
                        # Read back only allowlisted period-eight fields from the
                        # reopened real archive, without another history reconstruction.
                        from government import operating_world_eighth_projection as projection
                        self.assertIsNone(projection.from_archive(archive_db, as_of="2026-12-13"))
                        public_candidate = projection.from_archive(archive_db, as_of="2026-12-14")
                        self.assertEqual(public_candidate, projection.from_archive(
                            archive_db, as_of="2026-12-15"))
                        self.assertEqual(public_candidate["sourceResultId"], eighth.RESULT)
                        self.assertFalse(public_candidate["publicAdmissionEstablished"])
                        self.assertFalse(public_candidate["persistentHostedStorageEstablished"])
                        self.assertEqual(public_candidate["actualLedgerPostings"], [])
                        from government import operating_world_eighth_public as eighth_public
                        self.assertEqual(eighth_public.verify_archive_readback(public_candidate), eighth_public.PROJECTION)
                        altered = dict(public_candidate, actualOutcomes={"invented": 1})
                        with self.assertRaises(ValueError):
                            eighth_public.verify_archive_readback(altered)
                        for mode in corrective.MODES:
                            self.assertEqual(public_candidate["worlds"][mode]["budget"],
                                             receipt["worlds"][mode]["budget"])
                            self.assertEqual(public_candidate["worlds"][mode]["programs"],
                                             receipt["worlds"][mode]["programs"])
                            self.assertEqual(public_candidate["worlds"][mode]["housing"],
                                             {"priorClosing": 3, "opening": 13, "closing": 4})
                        self.assertEqual(state.check_history(archive_db), before_restore)
                    finally:
                        archive_db.close()
                # Exercise a new same-period housing alternative in the recovered
                # private branch, preserving the exact 23-record original prefix.
                from government import operating_world_eighth_housing_recovery as housing_recovery
                archive_db = state.connect(archive_path)
                try:
                    prefix = restore.rows(archive_db)
                    trial = housing_recovery.execute(archive_db)
                    self.assertTrue(trial["created"])
                    self.assertEqual(restore.rows(archive_db)[:23], prefix)
                    self.assertEqual(trial["history"]["recordCount"], 24)
                    decision = trial["record"]["proposal"]
                    self.assertFalse(decision["canonicalAdoption"])
                    self.assertFalse(decision["carryforwardEstablished"])
                    self.assertEqual(decision["actualLedgerPostings"], [])
                    for mode in housing_recovery.MODES:
                        w = decision["worlds"][mode]
                        q = p8["worlds"][mode]["proposal"]
                        self.assertEqual(w["failedCohort"], 4)
                        self.assertEqual(w["unitCostCents"], 2000000)
                        self.assertGreaterEqual(w["maximumFeasibleAttempts"], 2)
                        self.assertEqual(w["selectedAttempts"], 2)
                        outcome = w["selectedOutcome"]
                        self.assertEqual(outcome["additionalCompleted"], 1)
                        self.assertEqual(outcome["additionalAllocationCents"], 4000000)
                        self.assertEqual(outcome["closingState"]["core"]["housingEligible"], 3)
                        self.assertEqual(outcome["closingState"]["supplemental"], q["closingState"]["supplemental"])
                        self.assertEqual(outcome["simulatedBudget"]["allocatedCents"], 57650000)
                        self.assertEqual(outcome["simulatedBudget"]["unallocatedReservedCents"], 104850000)
                        self.assertEqual(outcome["resources"]["shared_staff_hours"]["demand"] -
                                         q["resources"]["shared_staff_hours"]["demand"], 40)
                        self.assertEqual(outcome["resources"]["shared_equipment_hours"]["demand"] -
                                         q["resources"]["shared_equipment_hours"]["demand"], 4)
                        self.assertEqual(outcome["resources"]["shared_servicing_review_slots"]["demand"] -
                                         q["resources"]["shared_servicing_review_slots"]["demand"], 2)
                        self.assertEqual(w["alternatives"][0]["targeted"]["additionalCompleted"], 0)
                        self.assertEqual(w["alternatives"][0]["targeted"]["additionalAllocationCents"], 4000000)
                        self.assertTrue(all(c["no_retry"]["additionalAllocationCents"] == 0
                                            for c in w["alternatives"]))
                        invalid = copy.deepcopy(q)
                        invalid["programs"]["planning"]["allocatedCents"] += 1
                        with self.assertRaises(ValueError):
                            housing_recovery.alternatives(invalid)
                    rows_after = restore.rows(archive_db)
                finally:
                    archive_db.close()
                archive_db = state.connect(archive_path)
                try:
                    self.assertEqual(state.check_history(archive_db), trial["history"])
                    self.assertEqual(restore.rows(archive_db), rows_after)
                    self.assertFalse(housing_recovery.execute(archive_db)["created"])
                    self.assertEqual(restore.rows(archive_db), rows_after)
                    # Reject silent loss of the recorded branch-local alternative
                    # before creating any ninth-period snapshot, agenda or ledger.
                    with self.assertRaisesRegex(ValueError, "Explicit eighth-housing disposition required before period nine"):
                        progression.execute(archive_db, expected_parent=next_period["record"]["id"],
                                            period=9, cutoff="2026-12-14")
                    self.assertEqual(restore.rows(archive_db), rows_after)
                    self.assertEqual(state.check_history(archive_db), trial["history"])
                    print("EIGHTH_HOUSING_UNRESOLVED_PROGRESSION_REJECTED", flush=True)
                    # Resolve explicitly on the isolated recovered branch. Check
                    # the decline comparator without persisting a conflicting choice.
                    alternative = trial["record"]
                    wrapper = json.loads(archive_db.execute(
                        "SELECT body FROM records WHERE kind='snapshot' AND record_id=?",
                        (decision["snapshotId"],)).fetchone()[0])
                    declined = housing_recovery.disposition(wrapper, alternative, "decline")
                    for mode in housing_recovery.MODES:
                        w = declined["proposal"]["worlds"][mode]
                        self.assertEqual(w["outcome"]["closingState"], w["originalClosingState"])
                        self.assertEqual(w["outcome"]["simulatedBudget"], w["originalBudget"])
                        self.assertEqual(w["outcome"]["resources"], w["originalResources"])
                        self.assertEqual(w["outcome"]["additionalSimulatedLedger"], [])
                    adopted = housing_recovery.execute_disposition(
                        archive_db, expected_alternative=alternative["id"], choice="adopt")
                    self.assertTrue(adopted["created"])
                    self.assertEqual(adopted["history"]["recordCount"], 25)
                    self.assertEqual(restore.rows(archive_db)[:24], rows_after)
                    disposition_rows = restore.rows(archive_db)
                    with self.assertRaises(ValueError):
                        housing_recovery.execute_disposition(
                            archive_db, expected_alternative=alternative["id"], choice="decline")
                    self.assertEqual(restore.rows(archive_db), disposition_rows)
                    self.assertFalse(housing_recovery.execute_disposition(
                        archive_db, expected_alternative=alternative["id"], choice="adopt")["created"])
                    # Reopen prior to continuation; no state is supplied by memory.
                    archive_db.close()
                    archive_db = state.connect(archive_path)
                    self.assertEqual(state.check_history(archive_db), adopted["history"])
                    ninth = progression.execute(archive_db, expected_parent=next_period["record"]["id"],
                                                period=9, cutoff="2026-12-14")
                    self.assertTrue(ninth["created"])
                    self.assertEqual(restore.rows(archive_db)[:25], disposition_rows)
                    parent = ninth["record"]["proposal"]["assumptions"]["parent"]
                    self.assertEqual(parent["housingCarryforward"]["recordId"], adopted["record"]["id"])
                    for mode in housing_recovery.MODES:
                        w = parent["housingCarryforward"]["worlds"][mode]
                        q = ninth["record"]["proposal"]["worlds"][mode]["proposal"]
                        self.assertEqual(q["priorClosingState"], w["outcome"]["closingState"])
                        self.assertEqual(q["priorClosingState"]["core"]["housingEligible"], 3)
                        self.assertEqual(w["outcome"]["additionalAllocationCents"], 4000000)
                        self.assertEqual(q["actualLedgerPostings"], [])
                    self.assertEqual(state.check_history(archive_db), ninth["history"])
                    self.assertFalse(progression.execute(archive_db, expected_parent=next_period["record"]["id"],
                                                        period=9, cutoff="2026-12-14")["created"])
                    print("EIGHTH_HOUSING_EXPLICIT_DISPOSITION_CARRYFORWARD_TEST_PASSED",
                          adopted["record"]["id"], ninth["record"]["id"], flush=True)
                finally:
                    archive_db.close()
                print("EIGHTH_HOUSING_RECOVERY_PRIVATE_TEST_PASSED", trial["record"]["id"], flush=True)
                print("CORRECTIVE_EIGHTH_ARCHIVE_IDENTITY_PASSED", eighth.RESULT, flush=True)
                print("CORRECTIVE_CARRYFORWARD_TEST_PASSED", next_period["record"]["id"], flush=True)
            finally:
                db.close()

    def _verify_bounded_receipt(self, retained, first, later, history):
        """Audit the executed alternatives without publishing private records or tapes."""
        import json
        import os

        self.assertEqual(first["id"], state.identity(first["proposal"]))
        self.assertEqual(later["id"], state.identity(later["proposal"]))
        ids = [row["id"] for row in history["records"]]
        self.assertEqual(ids[-3:], [retained["id"], first["id"], later["id"]])
        worlds = {}
        fixtures = coordinated.fixtures_from_recovery(retained)
        for mode in coordinated.MODES:
            fixture = fixtures[mode]
            opening = fixture["alternatives"]["no_retry"]
            target = fixture["alternatives"]["targeted"]["programRecovery"]
            schedule = first["proposal"]["worlds"][mode]
            phases = {}
            for name in ("declaredAlternatives", "stressAlternatives"):
                alternatives = {}
                for policy in coordinated.POLICIES:
                    outcome = schedule[name][policy]
                    self.assertTrue(outcome["admitted"])
                    cost = 0
                    demand = {k: v["demand"] for k, v in opening["resources"].items()}
                    programs = {}
                    for domain, row in outcome["programs"].items():
                        events = [e for e in outcome["events"] if e["domain"] == domain]
                        launches = sum(e["event"] == "launch" for e in events)
                        successes = sum(e["event"] == "result" and e["success"] for e in events)
                        results = sum(e["event"] == "result" for e in events)
                        self.assertEqual((row["attempts"], row["completed"], row["pending"]),
                                         (launches, successes, launches-results))
                        per = target[domain]
                        if launches:
                            self.assertGreater(per["attempts"], 0)
                            self.assertLessEqual(launches, per["attempts"])
                            cents, remainder = divmod(per["additionalAllocationCents"], per["attempts"])
                            self.assertEqual(remainder, 0)
                            cost += cents * launches
                            for resource in demand:
                                units, remainder = divmod(per["additionalResourceDemands"][resource],
                                                          per["attempts"])
                                self.assertEqual(remainder, 0)
                                demand[resource] += units * launches
                        if domain in coordinated.DOMAINS:
                            programs[domain] = {k: row[k] for k in ("attempts", "completed", "pending")}
                    self.assertEqual(cost, sum(row["cents"] for row in outcome["additionalSimulatedLedger"]))
                    self.assertEqual(cost, outcome["simulatedBudget"]["allocatedCents"]
                                     - opening["simulatedBudget"]["allocatedCents"])
                    self.assertEqual(cost, opening["simulatedBudget"]["unallocatedReservedCents"]
                                     - outcome["simulatedBudget"]["unallocatedReservedCents"])
                    self.assertEqual(demand, {k: v["demand"] for k, v in outcome["resources"].items()})
                    self.assertTrue(all(outcome["resources"][k]["capacity"] >= v for k, v in demand.items()))
                    self.assertEqual(outcome["actualLedgerPostings"], [])
                    self.assertEqual(outcome["transferCents"], 0)
                    alternatives[policy] = {"additionalAllocationCents": cost, "programs": programs,
                                            "holdingViolationTicks": len(outcome["holdingViolations"]),
                                            "inFlightCapacityVerified": outcome["inFlightCapacityVerified"]}
                self.assertEqual(alternatives["none"]["additionalAllocationCents"], 0)
                phases[name] = alternatives
            settled = later["proposal"]["worlds"][mode]
            prior = schedule["checkpoint"]["body"]["prior"]
            self.assertEqual(settled["newLaunches"], 0)
            self.assertEqual(settled["newAllocationCents"], 0)
            self.assertEqual(settled["resources"], prior["resources"])
            self.assertEqual(settled["simulatedBudget"], prior["simulatedBudget"])
            self.assertEqual(settled["actualLedgerPostings"], [])
            worlds[mode] = {"selectedPolicy": schedule["selectedPolicy"], **phases,
                            "reassessment": {"fromTick": settled["fromTick"],
                                             "throughTick": settled["reassessmentTick"],
                                             "newAllocationCents": settled["newAllocationCents"],
                                             "newLaunches": settled["newLaunches"],
                                             "holdingViolationTicks": len(settled["holdingViolations"]),
                                             "priorHoldingViolationTicks": len(settled["priorHoldingViolations"]),
                                             "programs": {d: {k: settled["programs"][d][k]
                                                              for k in ("attempts", "completed", "pending")}
                                                          for d in coordinated.DOMAINS}}}
        body = {"schemaVersion": "bounded-coordinated-test-receipt-v1",
                "classification": "isolated_synthetic_execution_test_not_canonical_adoption",
                "sourceCommit": os.environ.get("GITHUB_SHA"),
                "workflowRunId": os.environ.get("GITHUB_RUN_ID"),
                "baselineRecoveryRecordId": retained["id"],
                "scheduleRecordId": first["id"], "reassessmentRecordId": later["id"],
                "evidenceCutoff": first["proposal"]["cutoff"],
                "recordCount": len(ids), "worlds": worlds,
                "appendReopenAndDuplicateNoOpTested": True,
                "canonicalAdoption": False, "actualDecisionAdopted": False,
                "actualOutcomes": None, "realWorldActionAllowed": False,
                "empiricalModelValidated": False, "privateHistoryPublished": False,
                "publicationAllowed": False}
        # Bounded test summary only; no snapshot, raw proposal, full tape,
        # private database, actual observations or record bodies are emitted.
        receipt = {"body": body, "receiptId": state.identity(body)}
        encoded = json.dumps(receipt, sort_keys=True, separators=(",", ":"), allow_nan=False)
        self.assertLess(len(encoded.encode("utf-8")), 24000)
        from government import operating_world_coordinated_public as native
        projection = native.public_projection({"resultId": "31feb96109e0cd31ed03dc530f3f15fdaac4345f5c24abd238a21b5025193807",
                                               "period": 7, "evidenceCutoff": body["evidenceCutoff"]})
        self.assertEqual(native.summary_from_receipt(receipt), projection["summary"])
        tampered = copy.deepcopy(receipt)
        tampered["body"]["canonicalAdoption"] = True
        tampered["receiptId"] = state.identity(tampered["body"])
        with self.assertRaisesRegex(ValueError, "Unsafe coordinated test receipt"):
            native.summary_from_receipt(tampered)
        print("COORDINATED_TEST_RECEIPT " + encoded, flush=True)
