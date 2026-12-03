import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, evidence_checkpoint_public as public, evidence_checkpoint_journal as journal

class CheckpointPublication(unittest.TestCase):
    def test_exact_observed_prefix(self):
        p=public.public_projection()
        rows=journal.inspect(public.archive())
        self.assertEqual(p["schemaVersion"],"public-evidence-checkpoint-history-v2")
        self.assertEqual([row for page in p["pages"] for row in page["records"]],rows)
        self.assertEqual([(x["firstSequence"],x["lastSequence"]) for x in p["pages"]],[(1,10),(11,14)])
        self.assertTrue(all(len(journal.encode(x["records"]))<=32000 for x in p["pages"]))
        self.assertNotIn("records",p)
        self.assertEqual(p["recordCount"],len(rows))
        self.assertEqual(len(rows),14)
        self.assertEqual(rows[10]["receiptId"],"5fc5688d1870ab2990f34c8e1a2e0d1dd83d5e8a5a472be272e1933a1484705b")
        self.assertEqual(rows[13]["receiptId"],"e97a24a970dc93e1a25f5e0eaf63afb40db9d380075908f2f096af9037e9e64b")
        self.assertEqual([x["body"]["status"] for x in rows[10:]],["source_or_agenda_changed","no_change_in_retained_evidence_or_source_status","no_change_in_retained_evidence_or_source_status","source_or_agenda_changed"])
        self.assertEqual([x["body"]["checkpoint"]["sourceStatus"]["laterResearchRestrictionCount"] for x in rows[10:]],[14,14,14,15])
        self.assertTrue(all(x["body"]["checkpoint"]["evidenceComponentCount"]==727 for x in rows[10:]))
        self.assertEqual(rows[8]["receiptId"],"49f82acc4b25f3b2c39abac914f541935c00606f962cdbbe02c63b412c83aa0e")
        self.assertEqual(rows[9]["receiptId"],"cc35d924b04fe44276be6b381ae2da9978b25e31322dde34250f3c7676b44752")
        self.assertEqual(rows[8]["body"]["checkpoint"]["evidenceComponentCount"],724)
        self.assertEqual(rows[9]["body"]["checkpoint"]["evidenceComponentCount"],727)
        self.assertEqual(rows[9]["body"]["previousReceiptId"],rows[8]["receiptId"])
        self.assertEqual(rows[8]["body"]["cutoff"],"2026-12-02")
        self.assertEqual(rows[9]["body"]["cutoff"],"2026-12-03")
        self.assertEqual(rows[9]["body"]["workflowRunId"],"47005995335")
        self.assertEqual(rows[9]["body"]["changes"],{"agenda":False,"retainedEvidence":True,"sourceStatus":True})
        self.assertEqual(rows[9]["body"]["sourceRequestsDuringCheck"],0)
        self.assertEqual(rows[9]["body"]["observationsAdmittedDuringCheck"],0)
        self.assertFalse(rows[9]["body"]["simulatedDecisionAdopted"])
        self.assertEqual(rows[7]["receiptId"],"34783364230bd5cc35db231e3b72be9bcf1a7c118d079c08a74a8353016a9578")
        self.assertEqual(rows[7]["body"]["checkpoint"]["evidenceComponentCount"],707)
        self.assertEqual(rows[7]["body"]["changes"],{"agenda":False,"retainedEvidence":True,"sourceStatus":True})
        self.assertEqual(rows[7]["body"]["workflowRunId"],"46966007664")
        self.assertEqual(rows[7]["body"]["sourceRequestsDuringCheck"],0)
        self.assertEqual(rows[4]["receiptId"],"9dacee24b22078acfd07f12c4331be0ef9b824aa45ed46201275f8ba3f1342f1")
        self.assertEqual(rows[5]["receiptId"],"66d67545d38285fd6ea0368704c728d8c91bf4859da548295e0a9c970aba43b7")
        self.assertEqual(rows[6]["receiptId"],"0e74407d2ca53093ea24daddb87d2c5f8bb2cabae23270e3e75d5cc9f025e8b0")
        self.assertEqual(rows[4]["body"]["status"],"source_or_agenda_changed")
        self.assertEqual(rows[5]["body"]["status"],"no_change_in_retained_evidence_or_source_status")
        self.assertEqual(rows[6]["body"]["status"],"retained_evidence_changed")
        self.assertEqual(rows[5]["body"]["checkpoint"]["evidenceComponentCount"],694)
        self.assertEqual(rows[6]["body"]["checkpoint"]["evidenceComponentCount"],701)
        self.assertEqual(rows[6]["body"]["changes"],{"agenda":False,"retainedEvidence":True,"sourceStatus":False})
        self.assertEqual(rows[6]["body"]["workflowRunId"],"46959999617")
        self.assertTrue(all(x["body"]["workflowEvent"]=="push" for x in rows))
        self.assertEqual(rows[2]["receiptId"],"630e9784a2afe1560bfee21020be88c5628081a6681503304a675de920aa84c8")
        self.assertEqual(rows[3]["receiptId"],"da001a9c603682ec79d0e434cbae927327a98f7152e5422cafa3600fc2b5389a")
        self.assertEqual(rows[3]["body"]["status"],"retained_evidence_changed")
        self.assertEqual(rows[3]["body"]["checkpoint"]["reportedFactCount"],17)
        self.assertEqual(rows[3]["body"]["observationsAdmittedDuringCheck"],0)
        self.assertEqual(rows[1]["receiptId"],"b70dd318ca56e3cc1d33293b7ecce19577f556057f1ff79255b38ac4e8e5fec1")
        self.assertEqual(rows[1]["body"]["workflowRunId"],"46919039012")
        self.assertEqual(rows[1]["body"]["status"],"no_change_in_retained_evidence_or_source_status")
        self.assertEqual(rows[0]["body"]["workflowRunId"],"46909061350")
        self.assertEqual(rows[0]["body"]["workflowEvent"],"push")
        self.assertEqual(rows[0]["body"]["checkpoint"]["evidenceComponentCount"],673)
        self.assertEqual(rows[0]["body"]["checkpoint"]["agendaComponentCount"],11)
        self.assertEqual(rows[0]["body"]["checkpoint"]["heldSourceCount"],4)
        self.assertEqual(rows[0]["body"]["checkpoint"]["qualifiedSourceCount"],2)
        self.assertEqual(p["scheduledEvidenceCheckinCount"],sum(x["body"]["workflowEvent"]=="schedule" for x in rows))
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))
        self.assertFalse(p["recurringSourceAcquisitionEstablished"])
        self.assertFalse(p["recurringGovernmentCycleEstablished"])
        self.assertFalse(p["privateHistoryPublished"])

    def test_changed_or_extra_archive_fails_closed(self):
        files=public.archive()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for path,raw in files.items():
                target=root/public.FOLDER/path
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
            self.assertEqual(public.archive(root),files)
            target=root/public.FOLDER/"receipts/000001.json"
            x=copy.deepcopy(journal.inspect(files)[0])
            x["body"]["workflowEvent"]="schedule"
            x["receiptId"]=state.identity(x["body"])
            target.write_bytes(journal.encode(x))
            with self.assertRaises(ValueError):public.public_projection(root)
            target.write_bytes(files["receipts/000001.json"])
            (root/public.FOLDER/"extra.json").write_text("{}")
            with self.assertRaises(ValueError):public.public_projection(root)

    def test_page_bound_rejects_bad_sequence_and_oversized_record(self):
        rows=journal.inspect(public.archive())
        bad=copy.deepcopy(rows);bad[10]["body"]["sequence"]=10
        with self.assertRaisesRegex(ValueError,"sequence"):public.bounded_pages(bad)
        bad=copy.deepcopy(rows);bad[10]["extra"]="x"*32000
        with self.assertRaisesRegex(ValueError,"byte bound"):public.bounded_pages(bad)
        with self.assertRaisesRegex(ValueError,"coverage"):public.bounded_pages(rows*6)
