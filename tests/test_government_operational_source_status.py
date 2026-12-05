import copy
import json
from pathlib import Path
import tempfile
import unittest
from government import operational_source_status as o, city_state as state, population_evidence as pop, eccc_climate_hold as climate, census_housing_hold as census, hrm_rental_grant_hold as grant, bcsf_allocation_hold as allocation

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
        m=r["qualifiedSources"][1];self.assertEqual(m["sourceId"],"boc-overnight-2025")
        self.assertEqual(m["observationsAdmitted"],258);self.assertTrue(m["checks"]["independentExtractionMatched"])
        self.assertIsNone(m["municipalBorrowingRate"]);self.assertEqual(len(r["qualifiedSources"]),2)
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

    def test_exact_eccc_hold_and_cutoff_metadata(self):
        r=o.report();self.assertEqual(len(r["heldSources"]),5)
        h=r["heldSources"][1];self.assertEqual(h,climate.hold())
        self.assertEqual(h["journalHead"],"558d6abf89ab06aa4fd5b5ad6c4b5c97ccbac9f4")
        self.assertEqual(h["httpStatus"],200);self.assertEqual(h["rawResponseBytesAsRecorded"],351878)
        self.assertEqual(h["observationsAdmitted"],0);self.assertTrue(h["journalBytesVerified"])
        self.assertFalse(h["rawResponseRetained"]);self.assertFalse(h["rawResponseDigestIndependentlyVerified"])
        self.assertFalse(h["retryAllowed"]);self.assertFalse(h["preciseCauseEstablished"])
        self.assertEqual(h["availableByDate"],"2026-12-02")
        self.assertEqual(r["latestCheckpointAvailableByDate"],max(x["availableByDate"] for x in r["heldSources"]+r["qualifiedSources"]))
        self.assertEqual(r["availableByDate"],max(r["heldSources"][0]["availableByDate"],r["qualifiedSources"][0]["availableByDate"]))

    def test_exact_census_hold_and_tamper_refusal(self):
        import shutil
        h=census.hold()
        self.assertEqual(o.report()["heldSources"][2],h)
        self.assertEqual(h["httpStatus"],403);self.assertEqual(h["sourceRequests"],1)
        self.assertEqual(h["observationsAdmitted"],0);self.assertFalse(h["downloadAttempted"])
        self.assertFalse(h["retryAllowed"]);self.assertFalse(h["preciseCauseEstablished"])
        self.assertEqual(h["availableByDate"],"2026-12-02")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);target=root/census.FOLDER
            shutil.copytree(state.ROOT/census.FOLDER,target)
            self.assertEqual(census.hold(root),h)
            p=target/"attempts/000001/outcome.json";p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"byte identity mismatch"):census.hold(root)

    def test_exact_grant_transport_hold(self):
        import shutil
        h=grant.hold()
        self.assertEqual(o.report()["heldSources"][3],h)
        self.assertEqual(h["failureCode"],"transport_error")
        self.assertEqual(h["observationsAdmitted"],0)
        self.assertIsNone(h["httpStatus"])
        self.assertFalse(h["retryAllowed"])
        self.assertFalse(h["preciseCauseEstablished"])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);target=root/grant.FOLDER
            shutil.copytree(state.ROOT/grant.FOLDER,target)
            self.assertEqual(grant.hold(root),h)
            p=target/"attempts/000001/outcome.json";p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"byte identity mismatch"):grant.hold(root)

    def test_recovered_provincial_allocation_hold_and_tamper(self):
        import shutil
        h=allocation.hold()
        self.assertEqual(o.report()["heldSources"][4],h)
        self.assertEqual((h["httpStatus"],h["observationsAdmitted"],h["failureCode"]),(200,0,"unexpected_representation"))
        self.assertEqual(h["availableByDate"],"2026-12-05")
        self.assertIsNone(h["currentFunding"])
        for key in ("retryAllowed","rawResponseRetained","applicationPublicationAllowed","modelAdmissionAllowed"):
            self.assertFalse(h[key])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);target=root/allocation.FOLDER
            shutil.copytree(state.ROOT/allocation.FOLDER,target)
            self.assertEqual(allocation.hold(root),h)
            p=target/"attempts/000001/outcome.json";p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"byte identity mismatch"):allocation.hold(root)

    def test_eccc_hold_archive_tamper_refused(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);target=root/climate.FOLDER
            shutil.copytree(state.ROOT/climate.FOLDER,target)
            shutil.copyfile(state.ROOT/"government/eccc-climate-policy.json",root/"government/eccc-climate-policy.json")
            self.assertEqual(climate.hold(root),climate.hold())
            p=target/"attempts/000001/outcome.json";p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"byte identity mismatch"):climate.hold(root)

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

    def test_self_consistent_checkpoint_rewrite_rejected(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);target=root/o.HOLD_FOLDER
            shutil.copytree(state.ROOT/o.HOLD_FOLDER,target)
            shutil.copyfile(state.ROOT/"government/statcan-labour-policy.json",
                            root/"government/statcan-labour-policy.json")
            checkpoint=target/"checkpoint.json"
            original=checkpoint.read_bytes()
            altered=json.loads(original)
            altered["journalHead"]="0"*40
            checkpoint.write_text(json.dumps(altered),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"checkpoint identity mismatch"):o.hold(root)
            checkpoint.write_bytes(original)
            self.assertEqual(o.hold(root),o.hold())
            outcome=target/"journal/attempts/000001/outcome.json"
            body=outcome.read_bytes()+b" "
            outcome.write_bytes(body)
            altered=json.loads(original)
            altered["files"]["attempts/000001/outcome.json"]={"gitBlob":state.git_blob_hash(body),"bytes":len(body)}
            checkpoint.write_text(json.dumps(altered),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"checkpoint identity mismatch"):o.hold(root)

if __name__=="__main__":unittest.main()
