import copy
import json
from pathlib import Path
import tempfile
import unittest
from government import operational_source_status as o, city_state as state, population_evidence as pop

class OperationalSourceStatus(unittest.TestCase):
    def test_actual_held_and_qualified_checkpoint_identity(self):
        r=o.report()
        self.assertEqual(r["reportId"],state.identity({k:v for k,v in r.items() if k!="reportId"}))
        self.assertEqual(r["inventory"]["originalReferences"],139)
        self.assertEqual(r["inventory"]["originalDistinctURLs"],121)
        self.assertEqual(r["inventory"]["retainedRestrictionURLCount"],19)
        self.assertFalse(r["inventory"]["canonicalHistoryComplete"])
        p=r["qualifiedSources"][0];self.assertEqual(p["projectionId"],pop.public_projection()["projectionId"])
        self.assertEqual(p["observationsAdmitted"],5);self.assertTrue(p["originalBytesVerified"])
        h=r["heldSources"][0]
        self.assertEqual(h["journalHead"],"8ef18bcb765bac1db9e21eeac144b51a8a1b1b0b")
        self.assertEqual(h["requestMethods"],["getCubeMetadata"])
        self.assertEqual(h["sourceRequests"],1);self.assertEqual(h["observationsAdmitted"],0)
        self.assertIsNone(h["httpStatus"]);self.assertIsNone(h["currentAccessibility"])
        self.assertFalse(h["preciseCauseEstablished"]);self.assertFalse(h["actualPublisherDenialEstablished"])
        self.assertFalse(h["retryAllowed"]);self.assertFalse(h["rawResponseRetained"])
        self.assertEqual(r["sourceRequestsDuringReport"],0);self.assertFalse(r["unrestrictedCollectionAuthorized"])
        self.assertIsNone(r["currentFinancialPosition"]);self.assertIsNone(r["currentDistrictGeometry"])
        self.assertTrue(all(not row["sourceRequestsAuthorized"] for group in r["dependencyBacklog"] for row in group["references"]))

    def test_held_bytes_cannot_be_rewritten(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);target=root/o.HOLD_FOLDER
            shutil.copytree(state.ROOT/o.HOLD_FOLDER,target)
            policy=root/"government/statcan-labour-policy.json"
            shutil.copyfile(state.ROOT/"government/statcan-labour-policy.json",policy)
            self.assertEqual(o.hold(root),o.hold())
            outcome=target/"journal/attempts/000001/outcome.json"
            outcome.write_bytes(outcome.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"byte identity mismatch"):o.hold(root)

if __name__=="__main__":unittest.main()
