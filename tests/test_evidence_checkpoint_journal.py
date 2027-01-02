"""No network source requests: test exact retained evidence and journal invariants."""
import copy
import unittest
from unittest.mock import patch
from government import city_state as state, evidence_checkpoint_journal as journal

class EvidenceCheckpointJournalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.now="2026-12-02T23:59:59+00:00"
        cls.checkpoint=journal.checkpoint(state.ROOT,cls.now)

    def receipt(self,run="123456789",event="push",when=None,previous=None,checkpoint=None):
        return journal.make(copy.deepcopy(self.checkpoint if checkpoint is None else checkpoint),
                            "a"*40,run,event,when or self.now,previous)

    def test_exact_current_checkpoint(self):
        c=self.checkpoint
        self.assertEqual(c,journal.checkpoint(state.ROOT,self.now))
        self.assertEqual(c["qualifiedSourceCount"],2)
        self.assertEqual(c["heldSourceCount"],4)
        self.assertEqual(sum(q["observationsAdmitted"] for q in c["sourceStatus"]["scopes"]),263)
        self.assertGreater(c["evidenceComponentCount"],0)
        self.assertGreater(c["agendaComponentCount"],0)
        self.assertNotIn("facts",c)
        self.assertEqual((c["reportedEntityCount"],c["reportedFactCount"]),(2,17))
        self.assertEqual(c["sourceStatus"]["legacyRestrictionURLCount"],19)
        self.assertEqual(c["sourceStatus"]["laterResearchRestrictionCount"],12)

    def test_recovered_allocation_hold_not_retroactive(self):
        prior=journal.checkpoint(state.ROOT,"2026-12-05T18:04:51.852450+00:00")
        self.assertEqual(prior["sourceStatusIdentity"],"c66e51d79f804e379f13553d6015b0c1a4a725b6833d384de2db0cbf8ddada32")
        self.assertEqual(prior["heldSourceCount"],4)
        before=journal.checkpoint(state.ROOT,"2026-12-05T20:49:24+00:00")
        after=journal.checkpoint(state.ROOT,"2026-12-05T20:49:25+00:00")
        self.assertEqual(before["heldSourceCount"],4)
        self.assertEqual(after["heldSourceCount"],5)
        self.assertEqual(before["evidenceIdentity"],after["evidenceIdentity"])
        self.assertEqual(before["agendaIdentity"],after["agendaIdentity"])
        self.assertEqual(before["qualifiedSourceCount"],after["qualifiedSourceCount"])
        self.assertEqual(sum(x["observationsAdmitted"] for x in after["sourceStatus"]["scopes"]),263)
        self.assertEqual(journal.compare(after,{"body":{"checkpoint":before}}),("source_or_agenda_changed",{"retainedEvidence":False,"agenda":False,"sourceStatus":True}))

    def test_housing_programme_changes_checkpoint_not_source_or_policy(self):
        old=state.snapshot(state.ROOT,"2026-12-01")
        self.assertEqual(journal.housing_components(state.ROOT,old),{})
        a=journal.housing_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02"))
        b=journal.housing_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03"))
        self.assertEqual(a,b)
        self.assertEqual(len(a),7)
        self.assertEqual(sum(k.startswith("housing-spa:fact:") for k in a),6)
        self.assertIn("housing-spa:context",a)
        self.assertTrue(any(k.endswith(":underway_or_complete") for k in a))
        with patch.object(journal,"housing_components",return_value={}):
            prior=journal.checkpoint(state.ROOT,self.now)
        self.assertEqual(self.checkpoint["evidenceComponentCount"],prior["evidenceComponentCount"]+7)
        self.assertNotEqual(self.checkpoint["evidenceIdentity"],prior["evidenceIdentity"])
        for key in ("reportedContextIdentity","reportedEntityCount","reportedFactCount","agendaIdentity","sourceStatusIdentity"):
            self.assertEqual(self.checkpoint[key],prior[key])
        before=self.receipt(checkpoint=prior)
        after=self.receipt(run="123456790",previous=before)
        self.assertEqual(after["body"]["status"],"retained_evidence_changed")
        self.assertEqual(after["body"]["changes"],{"retainedEvidence":True,"agenda":False,"sourceStatus":False})
        self.assertFalse(after["body"]["simulatedDecisionAdopted"])
        self.assertEqual(after["body"]["observationsAdmittedDuringCheck"],0)

    def test_budget_approval_changes_checkpoint_not_policy(self):
        self.assertEqual(journal.budget_approval_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-01")),{})
        a=journal.budget_approval_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02"))
        self.assertEqual(a,journal.budget_approval_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03")))
        self.assertEqual(len(a),6)
        self.assertEqual(sum(k.startswith("budget-approval:fact:") for k in a),5)
        with patch.object(journal,"budget_approval_components",return_value={}):
            prior=journal.checkpoint(state.ROOT,self.now)
        self.assertEqual(self.checkpoint["evidenceComponentCount"],prior["evidenceComponentCount"]+6)
        self.assertNotEqual(self.checkpoint["evidenceIdentity"],prior["evidenceIdentity"])
        self.assertEqual(self.checkpoint["agendaIdentity"],prior["agendaIdentity"])
        self.assertEqual(self.checkpoint["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        after=self.receipt(run="123456790",previous=self.receipt(checkpoint=prior))
        self.assertEqual(after["body"]["changes"],{"retainedEvidence":True,"agenda":False,"sourceStatus":False})
        self.assertFalse(after["body"]["simulatedDecisionAdopted"])
        self.assertEqual(after["body"]["observationsAdmittedDuringCheck"],0)

    def test_next_day_cutoff_adds_research_holds_and_planning_context(self):
        tomorrow=journal.checkpoint(state.ROOT,"2026-12-03T00:00:00+00:00")
        a=self.receipt()
        b=self.receipt(run="123456790",event="schedule",when="2026-12-03T00:00:00+00:00",previous=a,checkpoint=tomorrow)
        self.assertNotEqual(a["body"]["checkpoint"]["snapshotId"],b["body"]["checkpoint"]["snapshotId"])
        self.assertEqual(tomorrow["sourceStatus"]["laterResearchRestrictionCount"],18)
        self.assertEqual(b["body"]["status"],"retained_evidence_changed")
        self.assertEqual(tomorrow["evidenceComponentCount"],self.checkpoint["evidenceComponentCount"]+8+11+7+5+5+9+7+6+9)
        self.assertEqual(b["body"]["changes"],{"retainedEvidence":True,"agenda":True,"sourceStatus":True})
        self.assertFalse(b["body"]["simulatedDecisionAdopted"])
        self.assertEqual(b["body"]["observationsAdmittedDuringCheck"],0)
        self.assertEqual(b["body"]["workflowEvent"],"schedule") # fixture, not an actual run
        later=journal.checkpoint(state.ROOT,"2026-12-04T00:00:00+00:00")
        third=self.receipt(run="123456791",when="2026-12-04T00:00:00+00:00",previous=b,checkpoint=later)
        self.assertEqual(third["body"]["status"],"no_change_in_retained_evidence_or_source_status")
        self.assertEqual(third["body"]["changes"],{"retainedEvidence":False,"agenda":False,"sourceStatus":False})

    def test_actual_evidence_and_hold_changes_are_separate(self):
        a=self.receipt();c=copy.deepcopy(self.checkpoint)
        c["sourceStatus"]["legacyRestrictionURLCount"]+=1
        c["sourceStatusIdentity"]=journal.digest(c["sourceStatus"])
        b=self.receipt(run="123456790",previous=a,checkpoint=c)
        self.assertEqual(b["body"]["status"],"source_or_agenda_changed")
        self.assertFalse(b["body"]["changes"]["retainedEvidence"])
        c["evidenceIdentity"]="b"*64
        d=self.receipt(run="123456791",previous=b,checkpoint=c)
        self.assertEqual(d["body"]["status"],"retained_evidence_changed")

    def test_observed_v1_prefix_and_v2_checkpoint_compatibility(self):
        from government import evidence_checkpoint_public as public
        rows=journal.inspect(public.archive())
        self.assertEqual(len(rows),52)
        self.assertEqual([x["receiptId"] for x in rows[42:45]],["54ba46d427329fdca9cb7921b38a02d4fd3288a049a5fb589e183ec8d2a7a871","9e0959297698ef0e2dca07e4cfab9bec65286cd85c75bd8c9d9adadfcdf00ee4","e389170a4ae12408c9d787f83b4d477d0ab44c9fc8148c1792dc4971653efae8"])
        self.assertEqual([x["body"]["previousReceiptId"] for x in rows[42:45]],[x["receiptId"] for x in rows[41:44]])
        self.assertEqual([x["body"]["workflowEvent"] for x in rows[42:45]],["push","push","push"])
        self.assertEqual([x["body"]["workflowRunId"] for x in rows[42:45]],["47401504602","47412283801","47440635417"])
        self.assertEqual([x["body"]["observedAt"] for x in rows[42:45]],["2026-12-04T18:50:47.128906+00:00","2026-12-04T19:52:56.046663+00:00","2026-12-04T22:47:39.272904+00:00"])
        self.assertEqual([x["body"]["sourceCommit"] for x in rows[42:45]],["9f13de44514049ab330203af515a8fb0cea34c89","7903ec7d1d8736400c74470b37ed3b61463ae6b3","d2784ac925244efba4af7a44b34beedd0f4ed1d9"])
        self.assertEqual([x["body"]["checkpoint"]["sourceStatus"]["laterResearchRestrictionCount"] for x in rows[42:45]],[30,31,34])
        self.assertEqual([x["body"]["checkpoint"]["evidenceComponentCount"] for x in rows[42:45]],[799,799,799])
        self.assertEqual([x["body"]["checkpoint"]["agendaComponentCount"] for x in rows[42:45]],[17,17,17])
        self.assertEqual([x["body"]["changes"]["sourceStatus"] for x in rows[42:45]],[False,True,True])
        self.assertTrue(all(not x["body"]["changes"]["retainedEvidence"] and not x["body"]["changes"]["agenda"] and x["body"]["sourceRequestsDuringCheck"]==0 and x["body"]["observationsAdmittedDuringCheck"]==0 and not x["body"]["simulatedDecisionAdopted"] and not x["body"]["actualDecisionAdopted"] and x["body"]["actualLedgerPostings"]==[] for x in rows[42:45]))
        self.assertEqual([x["receiptId"] for x in rows[39:42]],["06e581adc3307d36b4b79a428fc26a52534cb066e15ba8ae8fd05046bf5cbe4b","48e0db48105b2163f98a2fde393cbce72c288a213a92a59e06653eebfd347198","e82fa3a0eb8bbc9ce1454df3b21c56dd35981dff41071eceab62772b41f72135"])
        self.assertEqual([x["body"]["previousReceiptId"] for x in rows[39:42]],[x["receiptId"] for x in rows[38:41]])
        self.assertEqual([x["body"]["workflowEvent"] for x in rows[39:42]],["push","push","schedule"])
        self.assertEqual([x["body"]["workflowRunId"] for x in rows[39:42]],["47377768955","47391172833","47393004230"])
        self.assertEqual([x["body"]["observedAt"] for x in rows[39:42]],["2026-12-04T16:39:05.012893+00:00","2026-12-04T17:54:05.028996+00:00","2026-12-04T18:03:04.878282+00:00"])
        self.assertEqual([x["body"]["sourceCommit"] for x in rows[39:42]],["160acc03fdc0489feb4d2c14898504756a1f729f","dd90111a99db2880186d52c3175988ca69f841c4","dd90111a99db2880186d52c3175988ca69f841c4"])
        self.assertEqual([x["body"]["checkpoint"]["sourceStatus"]["laterResearchRestrictionCount"] for x in rows[39:42]],[29,30,30])
        self.assertEqual([x["body"]["checkpoint"]["evidenceComponentCount"] for x in rows[39:42]],[799,799,799])
        self.assertEqual([x["body"]["checkpoint"]["agendaComponentCount"] for x in rows[39:42]],[17,17,17])
        self.assertEqual([x["body"]["changes"]["sourceStatus"] for x in rows[39:42]],[True,True,False])
        self.assertTrue(all(not x["body"]["changes"]["retainedEvidence"] and not x["body"]["changes"]["agenda"] and x["body"]["sourceRequestsDuringCheck"]==0 and x["body"]["observationsAdmittedDuringCheck"]==0 and not x["body"]["simulatedDecisionAdopted"] and not x["body"]["actualDecisionAdopted"] and x["body"]["actualLedgerPostings"]==[] for x in rows[39:42]))
        self.assertEqual(rows[19]["receiptId"],"94cc778b8a128604a44332f827a5bcaca976bd9c6672e8bf769ef89a0bfe7b07")
        self.assertEqual([x["receiptId"] for x in rows[20:22]],["52ab4b7a9b5281e3dc736d8aa5cffdf4eb73ed1fa61088907b3716b965f89366","3f58042a9ff74ac066d7d7647a042fb187d82253f4ab79ca30b562d207d5895d"])
        self.assertEqual([x["receiptId"] for x in rows[22:28]],[
            "03719937697de279380a05577e68f17aa826aef4d10cee9f51ae53eda7730ef4",
            "cb84935f7245a5ac2d6407a70c1fdfdf38c60609b574608107eca09ce1ed3308",
            "a9141582678080d7f0484b4e961a36b529d42ed7e8f59a454bee3604722c68f1",
            "d956ba41f3afd08d0ab9ed7609cf48505f267b5180fdc81c130221cf37afd77d",
            "a28e61f0f59b8fdad4c65076db9ff484df51a858b9ac2c06aaa2006f07f4e61f",
            "1be70ef2aadff9943c47ef48848eaedf8d49d8c0e4d2ba6656e1374aa427e17e"])
        self.assertEqual([x["body"]["checkpoint"]["evidenceComponentCount"] for x in rows[22:28]],[753,753,758,758,763,772])
        self.assertEqual([x["body"]["status"] for x in rows[22:28]],["no_change_in_retained_evidence_or_source_status","no_change_in_retained_evidence_or_source_status","retained_evidence_changed","no_change_in_retained_evidence_or_source_status","retained_evidence_changed","retained_evidence_changed"])
        self.assertTrue(all(x["body"]["workflowEvent"]=="push" for x in rows[22:28]))
        self.assertTrue(all(x["body"]["observationsAdmittedDuringCheck"]==0 for x in rows[22:28]))
        self.assertTrue(all(x["body"]["simulatedDecisionAdopted"] is False for x in rows[22:28]))
        self.assertEqual([x["receiptId"] for x in rows[28:33]],["875deb43a296b7837890fb640ab35e696e3b1f2e34ac0fc0f6c5b5214acc5b60","1db535358bd40777041a8cc6e3424674b5c5ca0f182ccb3d3a1bca610011de25","2f2d83d216a0a5d38100a27868e5853897cb0132f6fe4816510fb1da705dfa65","ddc4314ef25346872ba2d32126d14f91923c6a6285984f875e31069df0de11ef","8fe24b5d80e3b19be68bd15791768ecf36c592e4c27154cca8309835683f37ef"])
        self.assertEqual([x["receiptId"] for x in rows[33:36]],["a6cbf92a5bdfe33e6d92b548e178eb96c7c6293c0f71b3ab9feb55d145a2e56f","0785854d7d126222632fff2097d7ed6f14ed5f26e3c4d52f57e8f4f92bdad752","514f7ff6dd4065d40409a2e68c95705a9821c589a43d3fdc85fe7b0542a2a1d9"])
        self.assertEqual([x["body"]["checkpoint"]["sourceStatus"]["laterResearchRestrictionCount"] for x in rows[33:36]],[21,24,25])
        self.assertEqual([x["body"]["status"] for x in rows[33:36]],["no_change_in_retained_evidence_or_source_status","source_or_agenda_changed","source_or_agenda_changed"])
        self.assertEqual([x["body"]["workflowRunId"] for x in rows[33:36]],["47276435148","47326083582","47333444538"])
        self.assertEqual([x["body"]["checkpoint"]["evidenceComponentCount"] for x in rows[33:36]],[799,799,799])
        self.assertEqual([x["body"]["workflowRunId"] for x in rows[28:33]],["47195490059","47211390322","47217636885","47235486398","47261072978"])
        self.assertEqual([x["body"]["checkpoint"]["evidenceComponentCount"] for x in rows[28:33]],[779,794,794,794,799])
        self.assertEqual([x["body"]["changes"]["retainedEvidence"] for x in rows[28:33]],[True,True,False,False,True])
        self.assertEqual([x["body"]["previousReceiptId"] for x in rows[28:33]],[x["receiptId"] for x in rows[27:32]])
        self.assertEqual([x["body"]["previousReceiptId"] for x in rows[33:36]],[x["receiptId"] for x in rows[32:35]])
        self.assertEqual([x["receiptId"] for x in rows[36:39]],["78d40fe3dea3d4690ecff1fb8157d7ce0fc4d774d709c2bb2916adb04900d227","dd8015c0778b4a10f12f15586e90250aa9894259b0b453dbee0665aa18a13f49","42b3d58cf19c5bc25df5f0e20d9a5fcd87f2a9cf40051d6cc672f1693b26f429"])
        self.assertEqual([x["body"]["workflowRunId"] for x in rows[36:39]],["47343029816","47363437854","47369783028"])
        self.assertEqual([x["body"]["sourceCommit"] for x in rows[36:39]],["8aa041fc7ac8250820dec3b093708fc28f21f280","e74c087292e982b8e9b395c52eac0e004bef02b9","39321af1e807afce8e1f99178b121920474544d0"])
        self.assertEqual([x["body"]["observedAt"] for x in rows[36:39]],["2026-12-04T13:25:12.455639+00:00","2026-12-04T15:21:23.564706+00:00","2026-12-04T15:55:57.248854+00:00"])
        self.assertEqual([x["body"]["status"] for x in rows[36:39]],["no_change_in_retained_evidence_or_source_status","no_change_in_retained_evidence_or_source_status","source_or_agenda_changed"])
        self.assertEqual([x["body"]["checkpoint"]["sourceStatus"]["laterResearchRestrictionCount"] for x in rows[36:39]],[25,25,27])
        self.assertEqual([x["body"]["checkpoint"]["evidenceComponentCount"] for x in rows[36:39]],[799,799,799])
        self.assertEqual([x["body"]["checkpoint"]["agendaComponentCount"] for x in rows[36:39]],[17,17,17])
        self.assertEqual([x["body"]["changes"]["sourceStatus"] for x in rows[36:39]],[False,False,True])
        self.assertTrue(all(not x["body"]["changes"]["retainedEvidence"] and not x["body"]["changes"]["agenda"] and x["body"]["actualLedgerPostings"]==[] for x in rows[36:39]))
        self.assertEqual([x["body"]["previousReceiptId"] for x in rows[36:39]],[x["receiptId"] for x in rows[35:38]])
        self.assertTrue(all(x["body"]["workflowEvent"]=="push" and x["body"]["sourceRequestsDuringCheck"]==0
                            and x["body"]["observationsAdmittedDuringCheck"]==0
                            and x["body"]["actualDecisionAdopted"] is False
                            and x["body"]["simulatedDecisionAdopted"] is False for x in rows[28:41]))
        self.assertEqual([x["body"]["sequence"] for x in rows if x["body"]["workflowEvent"]=="schedule"],[17,42,50])
        self.assertEqual([x["receiptId"] for x in rows[8:10]],[
            "49f82acc4b25f3b2c39abac914f541935c00606f962cdbbe02c63b412c83aa0e",
            "cc35d924b04fe44276be6b381ae2da9978b25e31322dde34250f3c7676b44752"])
        self.assertEqual([x["body"]["checkpoint"]["evidenceComponentCount"] for x in rows[7:10]],[707,724,727])
        self.assertTrue(all(x["body"]["workflowEvent"]=="push" for x in rows[8:16]))
        self.assertEqual(rows[16]["body"]["workflowEvent"],"schedule")
        self.assertTrue(all(x["body"]["schemaVersion"]==journal.VERSION_V2 for x in rows[3:]))
        self.assertTrue(all(x["body"]["schemaVersion"]==journal.VERSION for x in rows[:3]))
        self.assertEqual(rows[3]["body"]["schemaVersion"],journal.VERSION_V2)
        self.assertTrue(rows[3]["body"]["changes"]["retainedEvidence"])
        self.assertTrue(rows[3]["body"]["changes"]["sourceStatus"])
        rows=rows[:3]
        self.assertEqual(rows[-1]["body"]["workflowEvent"],"push")
        v2=self.receipt(run="123456790",previous=rows[-1])
        self.assertEqual(v2["body"]["schemaVersion"],journal.VERSION_V2)
        self.assertTrue(v2["body"]["changes"]["retainedEvidence"])
        self.assertTrue(v2["body"]["changes"]["sourceStatus"])
        self.assertFalse(v2["body"]["changes"]["agenda"])
        self.assertFalse(v2["body"]["simulatedDecisionAdopted"])
        self.assertEqual(v2["body"]["observationsAdmittedDuringCheck"],0)
        with self.assertRaisesRegex(ValueError,"cannot downgrade"):
            journal.make(copy.deepcopy(rows[-1]["body"]["checkpoint"]),"a"*40,"123456791","push",self.now,v2)

    def test_replay_and_duplicate_run_rejected(self):
        a=self.receipt();b=self.receipt(run="123456790",previous=a)
        files={"scope.json":journal.encode(journal.SCOPE),"receipts/000001.json":journal.encode(a),"receipts/000002.json":journal.encode(b)}
        self.assertEqual(journal.inspect(files),[a,b])
        duplicate=self.receipt(previous=a)
        with self.assertRaises(ValueError):
            journal.inspect({**files,"receipts/000002.json":journal.encode(duplicate)})
        with self.assertRaises(ValueError):
            journal.inspect({"scope.json":journal.encode(journal.SCOPE),"receipts/000002.json":journal.encode(b)})

    def test_forged_policy_and_changed_status_fail_even_rehashed(self):
        a=self.receipt();bad=copy.deepcopy(a)
        bad["body"]["simulatedDecisionAdopted"]=True
        bad["receiptId"]=journal.digest(bad["body"])
        with self.assertRaises(ValueError):journal.validate(bad,None)
        bad=copy.deepcopy(a);bad["body"]["status"]="retained_evidence_changed"
        bad["receiptId"]=journal.digest(bad["body"])
        with self.assertRaises(ValueError):journal.validate(bad,None)

    def test_missing_scope_and_future_source_fail(self):
        with self.assertRaises(ValueError):journal.inspect({})
        with self.assertRaises(ValueError):
            journal.checkpoint(state.ROOT,"2026-12-02T00:00:00+00:00")

    def test_source_scope_count_mismatch(self):
        c=copy.deepcopy(self.checkpoint);c["heldSourceCount"]=0
        with self.assertRaises(ValueError):self.receipt(checkpoint=c)

if __name__=="__main__":unittest.main()
