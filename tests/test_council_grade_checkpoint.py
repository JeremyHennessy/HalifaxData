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
        self.assertEqual(len(rows),41)
        old=c.restrictions_at(rows,"2026-12-04T00:23:09.799123+00:00")
        self.assertEqual(len(old),18)
        self.assertEqual(c.restrictions_at(rows,c.REGISTER_NOT_BEFORE),rows[:20])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T00:49:09.999999+00:00"),rows[:20])
        self.assertEqual(c.restrictions_at(rows,c.TRAFFIC_NOT_BEFORE),rows[:21])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T10:46:09.999999+00:00"),rows[:21])
        self.assertEqual(c.restrictions_at(rows,c.FREEZE_NOT_BEFORE),rows[:23])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T10:52:57.999999+00:00"),rows[:23])
        self.assertEqual(c.restrictions_at(rows,c.TRANSIT_DRAFT_NOT_BEFORE),rows[:24])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T11:34:46.733441+00:00"),rows[:24])
        self.assertEqual(c.restrictions_at(rows,c.MILL_COVE_NOT_BEFORE),rows[:25])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T14:12:14.999999+00:00"),rows[:25])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T14:12:15+00:00"),rows[:25])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T14:21:17+00:00"),rows[:25])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T15:21:23.564706+00:00"),rows[:25])
        self.assertEqual(c.COUNCIL_DOCKET_NOT_BEFORE,c.UTILITY_NOTICE_NOT_BEFORE)
        self.assertEqual(c.restrictions_at(rows,c.COUNCIL_DOCKET_NOT_BEFORE),rows[:27])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T15:27:10.999999+00:00"),rows[:27])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T15:27:11+00:00"),rows[:27])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T15:37:59.999999+00:00"),rows[:27])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T15:38:00+00:00"),rows[:27])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T15:55:57.248854+00:00"),rows[:27])
        self.assertEqual(c.CAPITAL_PLAN_NOT_BEFORE,c.ROAD_ADVISORY_NOT_BEFORE)
        self.assertEqual(c.restrictions_at(rows,c.CAPITAL_PLAN_NOT_BEFORE),rows[:29])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T16:39:05.012893+00:00"),rows[:29])
        self.assertEqual(c.restrictions_at(rows,c.PROVINCIAL_ENGAGEMENT_NOT_BEFORE),rows[:30])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T18:03:04.878282+00:00"),rows[:30])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T18:26:02.999999+00:00"),rows[:30])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T18:26:03+00:00"),rows[:30])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T18:50:47.128906+00:00"),rows[:30])
        self.assertEqual(c.restrictions_at(rows,c.FINAL_BUDGET_NOT_BEFORE),rows[:31])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T19:52:56.046663+00:00"),rows[:31])
        self.assertEqual(c.restrictions_at(rows,c.SCHOOL_TRAVEL_NOT_BEFORE),rows[:32])
        self.assertEqual(c.restrictions_at(rows,"2026-12-04T20:19:50.999999+00:00"),rows[:32])
        self.assertEqual(c.restrictions_at(rows,c.FISCAL_SAFETY_REVIEW_NOT_BEFORE),rows[:34])
        self.assertEqual(c.restrictions_at(rows,"2026-12-05T01:48:48.999999+00:00"),rows[:34])
        self.assertEqual(c.restrictions_at(rows,c.HYDROGEN_REPORT_NOT_BEFORE),rows[:35])
        self.assertEqual(c.verify_restrictions(state.ROOT,rows),rows)
        for i in range(-1,-16,-1):
            bad=copy.deepcopy(rows)
            bad[i]["retryAllowed"]=True
            with self.assertRaisesRegex(ValueError,"must remain held"):
                c.verify_restrictions(state.ROOT,bad)
        with self.assertRaisesRegex(ValueError,"Missing or duplicate"):
            c.verify_restrictions(state.ROOT,rows[:-2])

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

    def test_pending_holds_preserve_original_operation_38(self):
        # Original journal c918dcc9cb8f42c112ab1c59df138682bd17b59f, receipt #38
        # dd8015c0778b4a10f12f15586e90250aa9894259b0b453dbee0665aa18a13f49
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-04T15:21:23.564706+00:00")
        after=journal.checkpoint(state.ROOT,c.COUNCIL_DOCKET_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],25)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionsIdentity"],"001fc85f743dbd5ca88c987aa2777ce6829b2c0fa0b2a783616597c0d04242e4")
        self.assertEqual(prior["sourceStatusIdentity"],"008aaab592615b0bfc6fe41b0fae743401bbefb4f1bd22b4f09f16da6875b291")
        self.assertEqual(prior["snapshotId"],"b3d70e4da4257b571e4757d095848797fa908993c32b220f862be56a5092575e")
        self.assertEqual(prior["agendaId"],"20cc4cb194ea8bb6a572ce8c030761da3ef2c18465f80d8ceff3c1b5c6aa86db")
        self.assertEqual(prior["evidenceIdentity"],"9e5b68a5a396e2b99e3a36fd850c6a30dcfae13db1d655d194024ee665332d36")
        self.assertEqual(prior["agendaIdentity"],"58202aacc7952ab6ad304a32257452a202bd8b2f91b3717f9526f8b5f98ec1c6")
        self.assertEqual(prior["evidenceComponentCount"],799)
        self.assertEqual(prior["agendaComponentCount"],17)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],27)
        self.assertEqual(prior["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(prior["agendaIdentity"],after["agendaIdentity"])
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])

    def test_pending_holds_preserve_original_operation_39(self):
        # Canonical journal 2727cc5e884b4a75a33f39c40e958b3e584f0c01; original receipt #39
        # 42b3d58cf19c5bc25df5f0e20d9a5fcd87f2a9cf40051d6cc672f1693b26f429; blob c68f9447bb78af415606bfb9dc577b4a047ac2f9.
        import json
        from government import evidence_checkpoint_journal as journal
        expected=json.loads(r'''{"agendaComponentCount":17,"agendaId":"20cc4cb194ea8bb6a572ce8c030761da3ef2c18465f80d8ceff3c1b5c6aa86db","agendaIdentity":"58202aacc7952ab6ad304a32257452a202bd8b2f91b3717f9526f8b5f98ec1c6","evidenceComponentCount":799,"evidenceIdentity":"9e5b68a5a396e2b99e3a36fd850c6a30dcfae13db1d655d194024ee665332d36","heldSourceCount":4,"qualifiedSourceCount":2,"reportedContextIdentity":"159c96b865fbd4e9548427db0d6d2053a1d858e97bef24e3be44dd34d597405f","reportedEntityCount":2,"reportedFactCount":17,"snapshotId":"b3d70e4da4257b571e4757d095848797fa908993c32b220f862be56a5092575e","sourceStatus":{"laterResearchRestrictionCount":27,"laterResearchRestrictionsIdentity":"9aa2282f2edb246601dd33ff16739d9db87cf936842ae6e7a511d4563f846854","legacyRestrictionURLCount":19,"scopes":[{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"d20d5bd3d8e3abccb20490ae48d69d4fa5d13d28","observationsAdmitted":258,"sourceId":"boc-overnight-2025","status":"qualified_historical_context"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"558d6abf89ab06aa4fd5b5ad6c4b5c97ccbac9f4","observationsAdmitted":0,"sourceId":"eccc-halifax-stanfield-2025","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"409d7904f80416b661db8ecf1de90ef8639b9a7c","observationsAdmitted":0,"sourceId":"federal-hrm-rental-grant-00058","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"191b501d9ea4982580992ddeba14f0ac2d35f767","observationsAdmitted":0,"sourceId":"statcan-census-2021-ns-csd-housing","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-01","journalHead":"8ef18bcb765bac1db9e21eeac144b51a8a1b1b0b","observationsAdmitted":0,"sourceId":"statcan-halifax-cma-labour","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-01","journalHead":"921d894f95c14ed6c7f32527bc42834cd06ee270","observationsAdmitted":5,"sourceId":"statcan-halifax-population","status":"qualified_historical_context"}]},"sourceStatusIdentity":"09b1d1ac42ede86730713726af446c25471e2572ff84b191c385e66f63476d8f"}''')
        prior=journal.checkpoint(state.ROOT,"2026-12-04T15:55:57.248854+00:00")
        after=journal.checkpoint(state.ROOT,c.CAPITAL_PLAN_NOT_BEFORE)
        self.assertEqual(prior,expected)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],27)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],29)
        self.assertEqual(prior["snapshotId"],after["snapshotId"])
        self.assertEqual(prior["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(prior["agendaIdentity"],after["agendaIdentity"])
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])
        self.assertEqual({k:v for k,v in prior.items() if k not in ("sourceStatus","sourceStatusIdentity")},{k:v for k,v in after.items() if k not in ("sourceStatus","sourceStatusIdentity")})

    def test_pending_hold_preserves_original_operation_40(self):
        import json
        from government import evidence_checkpoint_journal as journal
        expected=json.loads(r'''{"agendaComponentCount":17,"agendaId":"20cc4cb194ea8bb6a572ce8c030761da3ef2c18465f80d8ceff3c1b5c6aa86db","agendaIdentity":"58202aacc7952ab6ad304a32257452a202bd8b2f91b3717f9526f8b5f98ec1c6","evidenceComponentCount":799,"evidenceIdentity":"9e5b68a5a396e2b99e3a36fd850c6a30dcfae13db1d655d194024ee665332d36","heldSourceCount":4,"qualifiedSourceCount":2,"reportedContextIdentity":"159c96b865fbd4e9548427db0d6d2053a1d858e97bef24e3be44dd34d597405f","reportedEntityCount":2,"reportedFactCount":17,"snapshotId":"b3d70e4da4257b571e4757d095848797fa908993c32b220f862be56a5092575e","sourceStatus":{"laterResearchRestrictionCount":29,"laterResearchRestrictionsIdentity":"8162d6cd0b3e936091555ea14057fbb30931b66b95fe23a1afc02a865dec0311","legacyRestrictionURLCount":19,"scopes":[{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"d20d5bd3d8e3abccb20490ae48d69d4fa5d13d28","observationsAdmitted":258,"sourceId":"boc-overnight-2025","status":"qualified_historical_context"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"558d6abf89ab06aa4fd5b5ad6c4b5c97ccbac9f4","observationsAdmitted":0,"sourceId":"eccc-halifax-stanfield-2025","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"409d7904f80416b661db8ecf1de90ef8639b9a7c","observationsAdmitted":0,"sourceId":"federal-hrm-rental-grant-00058","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"191b501d9ea4982580992ddeba14f0ac2d35f767","observationsAdmitted":0,"sourceId":"statcan-census-2021-ns-csd-housing","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-01","journalHead":"8ef18bcb765bac1db9e21eeac144b51a8a1b1b0b","observationsAdmitted":0,"sourceId":"statcan-halifax-cma-labour","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-01","journalHead":"921d894f95c14ed6c7f32527bc42834cd06ee270","observationsAdmitted":5,"sourceId":"statcan-halifax-population","status":"qualified_historical_context"}]},"sourceStatusIdentity":"0898f8efa14b98d12376906559f93aef1d44ccec497333ef6d625a940c009fc0"}''')
        prior=journal.checkpoint(state.ROOT,"2026-12-04T16:39:05.012893+00:00")
        after=journal.checkpoint(state.ROOT,c.PROVINCIAL_ENGAGEMENT_NOT_BEFORE)
        self.assertEqual(prior,expected)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],29)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],30)
        self.assertNotEqual(prior["sourceStatusIdentity"],after["sourceStatusIdentity"])
        self.assertEqual({k:v for k,v in prior.items() if k not in ("sourceStatus","sourceStatusIdentity")},{k:v for k,v in after.items() if k not in ("sourceStatus","sourceStatusIdentity")})

    def test_final_budget_hold_preserves_original_operations_42_and_43(self):
        import json
        from government import evidence_checkpoint_journal as journal
        expected=json.loads(r'''{"agendaComponentCount":17,"agendaId":"20cc4cb194ea8bb6a572ce8c030761da3ef2c18465f80d8ceff3c1b5c6aa86db","agendaIdentity":"58202aacc7952ab6ad304a32257452a202bd8b2f91b3717f9526f8b5f98ec1c6","evidenceComponentCount":799,"evidenceIdentity":"9e5b68a5a396e2b99e3a36fd850c6a30dcfae13db1d655d194024ee665332d36","heldSourceCount":4,"qualifiedSourceCount":2,"reportedContextIdentity":"159c96b865fbd4e9548427db0d6d2053a1d858e97bef24e3be44dd34d597405f","reportedEntityCount":2,"reportedFactCount":17,"snapshotId":"b3d70e4da4257b571e4757d095848797fa908993c32b220f862be56a5092575e","sourceStatus":{"laterResearchRestrictionCount":30,"laterResearchRestrictionsIdentity":"64a282282ebfa7d84e37067f2ab3e6b64acc3d24b72b0711df2586d4340865a1","legacyRestrictionURLCount":19,"scopes":[{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"d20d5bd3d8e3abccb20490ae48d69d4fa5d13d28","observationsAdmitted":258,"sourceId":"boc-overnight-2025","status":"qualified_historical_context"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"558d6abf89ab06aa4fd5b5ad6c4b5c97ccbac9f4","observationsAdmitted":0,"sourceId":"eccc-halifax-stanfield-2025","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"409d7904f80416b661db8ecf1de90ef8639b9a7c","observationsAdmitted":0,"sourceId":"federal-hrm-rental-grant-00058","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"191b501d9ea4982580992ddeba14f0ac2d35f767","observationsAdmitted":0,"sourceId":"statcan-census-2021-ns-csd-housing","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-01","journalHead":"8ef18bcb765bac1db9e21eeac144b51a8a1b1b0b","observationsAdmitted":0,"sourceId":"statcan-halifax-cma-labour","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-01","journalHead":"921d894f95c14ed6c7f32527bc42834cd06ee270","observationsAdmitted":5,"sourceId":"statcan-halifax-population","status":"qualified_historical_context"}]},"sourceStatusIdentity":"42bf1b901d9d1a73779dc6c44472a1b0e1694ed6f26b56e1f782c651840eba34"}''')
        before=journal.checkpoint(state.ROOT,"2026-12-04T18:03:04.878282+00:00")
        intervening=journal.checkpoint(state.ROOT,"2026-12-04T18:50:47.128906+00:00")
        after=journal.checkpoint(state.ROOT,c.FINAL_BUDGET_NOT_BEFORE)
        self.assertEqual(before,expected)
        self.assertEqual(intervening,expected)
        self.assertEqual(c.FINAL_BUDGET_NOT_BEFORE,"2026-12-04T18:50:47.128907+00:00")
        self.assertEqual(before["sourceStatus"]["laterResearchRestrictionCount"],30)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],31)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionsIdentity"],"ea3cf1656494899a5912e59887a750e25c48085087f6f27276e16cf74e58621c")
        self.assertEqual({k:v for k,v in before.items() if k not in ("sourceStatus","sourceStatusIdentity")},{k:v for k,v in after.items() if k not in ("sourceStatus","sourceStatusIdentity")})

    def test_school_travel_hold_preserves_original_operation_44(self):
        import json
        from government import evidence_checkpoint_journal as journal
        expected=json.loads(r'''{"agendaComponentCount":17,"agendaId":"20cc4cb194ea8bb6a572ce8c030761da3ef2c18465f80d8ceff3c1b5c6aa86db","agendaIdentity":"58202aacc7952ab6ad304a32257452a202bd8b2f91b3717f9526f8b5f98ec1c6","evidenceComponentCount":799,"evidenceIdentity":"9e5b68a5a396e2b99e3a36fd850c6a30dcfae13db1d655d194024ee665332d36","heldSourceCount":4,"qualifiedSourceCount":2,"reportedContextIdentity":"159c96b865fbd4e9548427db0d6d2053a1d858e97bef24e3be44dd34d597405f","reportedEntityCount":2,"reportedFactCount":17,"snapshotId":"b3d70e4da4257b571e4757d095848797fa908993c32b220f862be56a5092575e","sourceStatus":{"laterResearchRestrictionCount":31,"laterResearchRestrictionsIdentity":"ea3cf1656494899a5912e59887a750e25c48085087f6f27276e16cf74e58621c","legacyRestrictionURLCount":19,"scopes":[{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"d20d5bd3d8e3abccb20490ae48d69d4fa5d13d28","observationsAdmitted":258,"sourceId":"boc-overnight-2025","status":"qualified_historical_context"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"558d6abf89ab06aa4fd5b5ad6c4b5c97ccbac9f4","observationsAdmitted":0,"sourceId":"eccc-halifax-stanfield-2025","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"409d7904f80416b661db8ecf1de90ef8639b9a7c","observationsAdmitted":0,"sourceId":"federal-hrm-rental-grant-00058","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-02","journalHead":"191b501d9ea4982580992ddeba14f0ac2d35f767","observationsAdmitted":0,"sourceId":"statcan-census-2021-ns-csd-housing","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-01","journalHead":"8ef18bcb765bac1db9e21eeac144b51a8a1b1b0b","observationsAdmitted":0,"sourceId":"statcan-halifax-cma-labour","status":"held"},{"attemptId":"000001","availableByDate":"2026-12-01","journalHead":"921d894f95c14ed6c7f32527bc42834cd06ee270","observationsAdmitted":5,"sourceId":"statcan-halifax-population","status":"qualified_historical_context"}]},"sourceStatusIdentity":"014946321e5d9310840290299d9ddf89c4fa08e4a3acdebb0e2702917ae3e4f0"}''')
        before=journal.checkpoint(state.ROOT,"2026-12-04T19:52:56.046663+00:00")
        after=journal.checkpoint(state.ROOT,c.SCHOOL_TRAVEL_NOT_BEFORE)
        self.assertEqual(before,expected)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],32)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionsIdentity"],"ad7a1950bff46cc5f0039dce3fd149b4057b77693e2806d0e35079c38108dae7")
        self.assertEqual({k:v for k,v in before.items() if k not in ("sourceStatus","sourceStatusIdentity")},{k:v for k,v in after.items() if k not in ("sourceStatus","sourceStatusIdentity")})

    def test_fiscal_safety_restrictions_preserve_earlier_contract(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-04T20:19:50.999999+00:00")
        after=journal.checkpoint(state.ROOT,c.FISCAL_SAFETY_REVIEW_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],32)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionsIdentity"],"ad7a1950bff46cc5f0039dce3fd149b4057b77693e2806d0e35079c38108dae7")
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],34)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionsIdentity"],"a6be4c6199a6248c7ece6bc24ac69c25d467778a9919d7bb0862c9deb860fc6f")
        self.assertEqual({k:v for k,v in prior.items() if k not in ("sourceStatus","sourceStatusIdentity")},{k:v for k,v in after.items() if k not in ("sourceStatus","sourceStatusIdentity")})

    def test_hydrogen_report_hold_changes_only_source_status(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-05T01:48:48.999999+00:00")
        after=journal.checkpoint(state.ROOT,c.HYDROGEN_REPORT_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],34)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionsIdentity"],"a6be4c6199a6248c7ece6bc24ac69c25d467778a9919d7bb0862c9deb860fc6f")
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],35)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionsIdentity"],"d5c439ab5e24a35ddb2d33d415c1e829178b0f16cff712ab5fda9f5d9ee09baf")
        self.assertEqual({k:v for k,v in prior.items() if k not in ("sourceStatus","sourceStatusIdentity")},{k:v for k,v in after.items() if k not in ("sourceStatus","sourceStatusIdentity")})
        rows=recovery.inspect()["laterResearchRestrictions"]
        with self.assertRaisesRegex(ValueError,"Missing or duplicate hydrogen demonstration restriction"):
            c.verify_restrictions(state.ROOT,[row for row in rows if row["id"] != c.HYDROGEN_REPORT_HOLD])

    def test_herring_cove_holds_preserve_operation_64_source_status(self):
        from government import evidence_checkpoint_journal as journal
        prior=journal.checkpoint(state.ROOT,"2026-12-08T21:27:40.973764+00:00")
        after=journal.checkpoint(state.ROOT,c.HERRING_COVE_HOLDS_NOT_BEFORE)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionCount"],35)
        self.assertEqual(prior["sourceStatus"]["laterResearchRestrictionsIdentity"],"d5c439ab5e24a35ddb2d33d415c1e829178b0f16cff712ab5fda9f5d9ee09baf")
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],38)
        self.assertEqual({k:v for k,v in prior.items() if k not in ("sourceStatus","sourceStatusIdentity")},{k:v for k,v in after.items() if k not in ("sourceStatus","sourceStatusIdentity")})
        rows=recovery.inspect()["laterResearchRestrictions"]
        self.assertEqual(c.restrictions_at(rows,"2026-12-08T23:46:56.999999+00:00"),rows[:35])
        self.assertEqual(c.restrictions_at(rows,c.HERRING_COVE_HOLDS_NOT_BEFORE),rows[:38])
        for ident in c.HERRING_COVE_HOLDS:
            with self.assertRaisesRegex(ValueError,"Missing or duplicate Herring Cove"):
                c.verify_restrictions(state.ROOT,[row for row in rows if row["id"] != ident])

    def test_corridor_holds_preserve_prior_registration_and_receipts(self):
        from government import evidence_checkpoint_journal as journal
        before=journal.checkpoint(state.ROOT,"2026-12-09T04:46:09.999999+00:00")
        after=journal.checkpoint(state.ROOT,c.CORRIDOR_RESEARCH_HOLDS_NOT_BEFORE)
        self.assertEqual(before["sourceStatus"]["laterResearchRestrictionCount"],38)
        self.assertEqual(after["sourceStatus"]["laterResearchRestrictionCount"],41)
        self.assertEqual({k:v for k,v in before.items() if k not in ("sourceStatus","sourceStatusIdentity")},{k:v for k,v in after.items() if k not in ("sourceStatus","sourceStatusIdentity")})
        rows=recovery.inspect()["laterResearchRestrictions"]
        self.assertEqual(c.restrictions_at(rows,"2026-12-09T04:46:09.999999+00:00"),rows[:38])
        self.assertEqual(c.restrictions_at(rows,c.CORRIDOR_RESEARCH_HOLDS_NOT_BEFORE),rows)
        for ident in c.CORRIDOR_RESEARCH_HOLDS:
            with self.assertRaisesRegex(ValueError,"Missing or duplicate corridor"):
                c.verify_restrictions(state.ROOT,[row for row in rows if row["id"] != ident])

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
