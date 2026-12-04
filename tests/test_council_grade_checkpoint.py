import copy
import unittest
from unittest.mock import patch
from government import city_state as state, council_grade_checkpoint as c, evidence_recovery as recovery

class CouncilGradeCheckpointTests(unittest.TestCase):
    def test_version_boundary_and_stable_context(self):
        self.assertEqual(c.stable_components(state.ROOT,"2026-12-04T00:23:09.799123+00:00"),{})
        now=c.stable_components(state.ROOT,c.REGISTER_NOT_BEFORE)
        self.assertEqual(len(now),5)
        self.assertEqual(now,c.stable_components(state.ROOT,"2026-12-04T23:59:59+00:00"))
        for key,module,_ in c.CONTEXTS:
            self.assertEqual(now["council-grade:"+key],module.public_projection()["projectionId"])
        module=c.CONTEXTS[0][1]
        altered=copy.deepcopy(module.public_projection())
        altered["modelAdmissionAllowed"]=True
        altered["projectionId"]=state.identity({k:v for k,v in altered.items() if k!="projectionId"})
        with patch.object(module,"public_projection",return_value=altered):
            with self.assertRaisesRegex(ValueError,"context boundary mismatch"):
                c.stable_components(state.ROOT,c.REGISTER_NOT_BEFORE)

    def test_exact_restrictions_and_legacy_cutoff(self):
        rows=recovery.inspect()["laterResearchRestrictions"]
        self.assertEqual(len(rows),27)
        old=c.restrictions_at(rows,"2026-12-04T00:23:09.799123+00:00")
        self.assertEqual(len(old),18)
        self.assertEqual(c.restrictions_at(rows,c.REGISTER_NOT_BEFORE),rows[:-7])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T00:49:09.999999+00:00"),rows[:-7])
        self.assertEqual(c.restrictions_at(rows,c.TRAFFIC_NOT_BEFORE),rows[:-6])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T10:46:09.999999+00:00"),rows[:-6])
        self.assertEqual(c.restrictions_at(rows,c.FREEZE_NOT_BEFORE),rows[:-4])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T10:52:57.999999+00:00"),rows[:-4])
        self.assertEqual(c.restrictions_at(rows,c.TRANSIT_DRAFT_NOT_BEFORE),rows[:-3])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T11:34:46.733441+00:00"),rows[:-3])
        self.assertEqual(c.restrictions_at(rows,c.MILL_COVE_NOT_BEFORE),rows[:-2])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T14:12:14.999999+00:00"),rows[:-2])
        self.assertEqual(c.restrictions_at(rows,c.COUNCIL_DOCKET_NOT_BEFORE),rows[:-1])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T14:21:16.999999+00:00"),rows[:-1])
        self.assertEqual(c.restrictions_at(rows,c.UTILITY_NOTICE_NOT_BEFORE),rows)
        self.assertEqual(c.verify_restrictions(state.ROOT,rows),rows)
        for i in (-1,-2,-3,-4,-5,-6,-7,-8):
            bad=copy.deepcopy(rows)
            bad[i]["retryAllowed"]=True
            with self.assertRaisesRegex(ValueError,"must remain held"):
                c.verify_restrictions(state.ROOT,bad)
        with self.assertRaisesRegex(ValueError,"Missing or duplicate"):
            c.verify_restrictions(state.ROOT,rows[:-1])

    def test_traffic_registration_changes_only_source_status(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-04T00:49:09.999999+00:00")
        after=journal.checkpoint(state.ROOT,c.TRAFFIC_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],20)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],21)
        self.assertEqual(prior["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(prior["agendaIdentity"],after["agendaIdentity"])
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])

    def test_regulatory_registration_changes_only_source_status(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-04T10:46:09.999999+00:00")
        after=journal.checkpoint(state.ROOT,c.FREEZE_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],21)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],23)
        self.assertEqual(prior["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(prior["agendaIdentity"],after["agendaIdentity"])
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])

    def test_draft_transit_registration_changes_only_source_status(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-04T10:52:57.999999+00:00")
        after=journal.checkpoint(state.ROOT,c.TRANSIT_DRAFT_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],23)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],24)
        self.assertEqual(prior["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(prior["agendaIdentity"],after["agendaIdentity"])
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])

    def test_mill_cove_registration_changes_only_source_status(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-04T11:34:46.733441+00:00")
        after=journal.checkpoint(state.ROOT,c.MILL_COVE_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],24)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],25)
        self.assertEqual(prior["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(prior["agendaIdentity"],after["agendaIdentity"])
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])

    def test_docket_registration_changes_only_source_status(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-04T14:12:14.999999+00:00")
        after=journal.checkpoint(state.ROOT,c.COUNCIL_DOCKET_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],25)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],26)
        self.assertEqual(prior["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(prior["agendaIdentity"],after["agendaIdentity"])
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])

    def test_utility_notice_registration_changes_only_source_status(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-04T14:21:16.999999+00:00")
        after=journal.checkpoint(state.ROOT,c.UTILITY_NOTICE_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],26)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],27)
        self.assertEqual(prior["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(prior["agendaIdentity"],after["agendaIdentity"])
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])

    def test_fresh_process_source_and_local_server_import_orders(self):
        # Reproduce both cold-start paths that failed the original candidate.
        # Import only: no source admission, collection, server or model execution.
        import subprocess
        import sys
        for module in ("government.population_benchmark", "cityos.local_server",
                       "government.statcan_journal", "government.evidence_recovery"):
            with self.subTest(module=module):
                result = subprocess.run(
                    [sys.executable, "-c", "import " + module],
                    cwd=state.ROOT, capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
