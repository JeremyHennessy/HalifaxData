import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from government import evidence_intake as e

def blob(obj):return json.dumps(obj,separators=(",",":")).encode()
def put(root,name,raw):
    p=root/name;p.write_bytes(raw);p.chmod(0o600)
    return {"filename":name,"sha256":hashlib.sha256(raw).hexdigest()}

class PrivateIntake(unittest.TestCase):
    def package(self,root,kind,ref=None):
        raw=put(root,"original.dat",b"synthetic private source fixture")
        src=raw["sha256"]
        manifest={"schemaVersion":e.VERSION,"kind":kind,"referenceId":ref,
                  "sourceURL":"https://example.test/candidate","providedBy":"fixture provider","receivedOn":"2026-12-01",
                  "sourceArtifact":raw,"normalizedCandidate":None,"legalOrder":None,"metadata":None}
        if ref:
            refs=e.source_admission.inspect()["entries"]
            manifest["sourceURL"]=next(x["url"] for x in refs if x["id"]==ref)
        if kind=="finance":
            normalized={"perimeter":"hrm","statement":"operating_result","stage":"audited_actual_candidate","scope":"consolidated_candidate","currency":"CAD","unit":"integer_cad_cents",
                        "periodStart":"2025-04-01","periodEndExclusive":"2026-04-01","sourceArtifactSha256":src,
                        "rows":{k:{"cents":v,"locator":"fixture row"} for k,v in [("total_revenue",100),("total_expense",90),("reported_surplus_or_deficit",10)]}}
        elif kind=="vendor_disbursements":
            row={"paymentId":"fixture-payment","organizationLabel":"Fixture Organization","organizationId":None,"paymentDate":"2026-01-01","amountCents":None,"sourceLocator":"fixture row","sourceOwnedContractId":None,"sourceOwnedProjectId":None,"sourceOwnedInvoiceId":None}
            normalized={"schemaVersion":"org-disbursement-candidate-v1","perimeter":"hrm","sourceArtifactSha256":src,
                        "currency":"CAD","unit":"integer_cad_cents","stage":"source_reported_disbursement_candidate","periodStart":"2025-04-01","periodEndExclusive":"2026-04-01",
                        "records":[row,{**row,"paymentId":"fixture-two","amountCents":0,"sourceOwnedContractId":"fixture-contract"}]}
        elif kind=="housing_aggregate":
            row={"periodStart":"2026-01-01","periodEndExclusive":"2026-02-01","knownAt":"2026-03-01",
                 "count":None,"sourceFlag":"fixture_missing","sourceLocator":"fixture row"}
            normalized={"schemaVersion":"housing-aggregate-candidate-v1","sourceArtifactSha256":src,
                        "geographyKind":"halifax_cma","geographyId":"fixture-cma","geographyVintage":"fixture vintage",
                        "measure":"authorized_dwellings","unit":"dwelling_units","definitionLocator":"fixture definition",
                        "adjustment":"unadjusted","methodologyVintage":"fixture methodology",
                        "observations":[row,{**row,"periodStart":"2026-02-01","periodEndExclusive":"2026-03-01",
                                              "knownAt":"2026-04-01","count":0,"sourceFlag":"fixture_reported"}]}
        else:
            normalized={"type":"FeatureCollection","features":[{"type":"Feature","properties":{"id":i,"name":"Fixture "+str(i)},"geometry":{"type":"Polygon","coordinates":[[[i,40],[i+0.5,40],[i+0.5,40.5],[i,40.5],[i,40]]]}} for i in range(1,17)]}
            order=put(root,"order.dat",b"synthetic legal order")
            manifest["legalOrder"]=order
            manifest["metadata"]=put(root,"metadata.json",blob({"sourceArtifactSha256":src,"geometrySha256":hashlib.sha256(blob(normalized)).hexdigest(),"legalOrderSha256":order["sha256"],"idField":"id","nameField":"name","effectiveFrom":"2024-10-19","effectiveUntil":None,"knownAt":"2026-12-01","declaredCoordinateFormat":"RFC7946"}))
        manifest["normalizedCandidate"]=put(root,"candidate.json",blob(normalized))
        put(root,"intake.json",blob(manifest))
        return manifest,normalized

    def test_finance_hash_binding_and_retained_restriction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"finance","SI013")
            r=e.inspect(root)
            self.assertEqual(r["checks"]["arithmeticStatus"],"balances_exactly")
            self.assertTrue(r["reviewRequiredBeforeSourceRetry"])
            self.assertFalse(r["modelAdmissionAllowed"]);self.assertFalse(r["sourceAccessCleared"])
            self.assertEqual(r["sourceRequestsMade"],0)
            n["sourceArtifactSha256"]="a"*64;m["normalizedCandidate"]=put(root,"candidate.json",blob(n));put(root,"intake.json",blob(m))
            with self.assertRaisesRegex(ValueError,"not bound"):e.inspect(root)

    def test_vendor_missingness_and_no_record_exposure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"vendor_disbursements")
            r=e.inspect(root);c=r["checks"]
            self.assertEqual((c["candidateRows"],c["missingAmountRows"],c["zeroAmountRows"]),(2,1,1))
            self.assertFalse(c["contractJoinVerified"]);self.assertFalse(c["amountAggregationAllowed"])
            self.assertNotIn("Fixture Organization",json.dumps(r));self.assertNotIn("fixture-payment",json.dumps(r))
            n["records"][0]["bankAccount"]="synthetic private field";m["normalizedCandidate"]=put(root,"candidate.json",blob(n));put(root,"intake.json",blob(m))
            with self.assertRaisesRegex(ValueError,"fields"):e.inspect(root)

    def test_district_order_binding_not_authority_or_topology(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"district")
            r=e.inspect(root)
            self.assertEqual(r["checks"]["districtFeatureCount"],16)
            self.assertTrue(r["checks"]["simpleRingChecksPassed"])
            self.assertEqual(r["checks"]["ringsReviewed"],16)
            self.assertTrue(r["checks"]["strictInteriorOverlapScreenPassed"])
            self.assertEqual(r["checks"]["polygonPairsReviewed"],120)
            self.assertFalse(r["modelAdmissionAllowed"])
            self.assertEqual(r["sourceRequestsMade"],0)
            self.assertNotIn("Fixture 1",json.dumps(r))
            self.assertFalse(r["checks"]["legalEffectiveDatesVerified"])
            self.assertFalse(r["checks"]["topologyValidated"]);self.assertFalse(r["publicationAllowed"])
            put(root,"order.dat",b"tampered")
            with self.assertRaisesRegex(ValueError,"hash mismatch"):e.inspect(root)

    def test_hash_bound_but_self_crossing_district_candidate_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"district")
            n["features"][0]["geometry"]["coordinates"][0]=[[1,40],[5,44],[1,44],[4,40],[1,40]]
            m["normalizedCandidate"]=put(root,"candidate.json",blob(n))
            metadata=json.loads((root/"metadata.json").read_bytes())
            metadata["geometrySha256"]=m["normalizedCandidate"]["sha256"]
            m["metadata"]=put(root,"metadata.json",blob(metadata))
            put(root,"intake.json",blob(m))
            # The old structural check accepts this nonzero-area crossing ring.
            from government import geography
            structural=geography.district_structure(blob(n),id_field="id",name_field="name",
                                                    expected_sha256=m["normalizedCandidate"]["sha256"])
            self.assertEqual(structural["districtFeatureCount"],16)
            with self.assertRaisesRegex(ValueError,"Nonadjacent ring edges intersect"):e.inspect(root)

    def test_district_hole_preflight_rejects_outside_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"district")
            rings=n["features"][0]["geometry"]["coordinates"]
            rings.append([[1.1,40.1],[1.2,40.1],[1.2,40.2],[1.1,40.2],[1.1,40.1]])
            def bind():
                m["normalizedCandidate"]=put(root,"candidate.json",blob(n))
                metadata=json.loads((root/"metadata.json").read_bytes())
                metadata["geometrySha256"]=m["normalizedCandidate"]["sha256"]
                m["metadata"]=put(root,"metadata.json",blob(metadata))
                put(root,"intake.json",blob(m))
            bind()
            report=e.inspect(root)
            self.assertTrue(report["checks"]["strictHoleScreenPassed"])
            self.assertEqual(report["checks"]["holesReviewed"],1)
            self.assertFalse(report["checks"]["topologyValidated"])
            self.assertFalse(report["publicationAllowed"])
            rings[1]=[[1.6,40.1],[1.7,40.1],[1.7,40.2],[1.6,40.2],[1.6,40.1]]
            bind()
            from government import district_ring_review
            self.assertTrue(district_ring_review.review(blob(n),id_field="id",name_field="name",
                expected_sha256=m["normalizedCandidate"]["sha256"])["simpleRingChecksPassed"])
            with self.assertRaisesRegex(ValueError,"Hole outside shell"):e.inspect(root)

    def test_cross_district_overlap_rejected_after_hash_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"district")
            n["features"][1]["geometry"]["coordinates"][0]=[[1.25,40.25],[1.75,40.25],[1.75,40.75],[1.25,40.75],[1.25,40.25]]
            m["normalizedCandidate"]=put(root,"candidate.json",blob(n))
            metadata=json.loads((root/"metadata.json").read_bytes())
            metadata["geometrySha256"]=m["normalizedCandidate"]["sha256"]
            m["metadata"]=put(root,"metadata.json",blob(metadata))
            put(root,"intake.json",blob(m))
            from government import district_hole_screen
            self.assertTrue(district_hole_screen.review(blob(n),id_field="id",name_field="name",
                expected_sha256=m["normalizedCandidate"]["sha256"])["strictHoleScreenPassed"])
            with self.assertRaisesRegex(ValueError,"Positive-area polygon interior overlap"):e.inspect(root)

    def test_district_overlap_preflight_rejects_hash_bound_overlaps(self):
        from government import district_hole_screen, district_overlap_screen
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"district")
            def bind():
                m["normalizedCandidate"]=put(root,"candidate.json",blob(n))
                metadata=json.loads((root/"metadata.json").read_bytes())
                metadata["geometrySha256"]=m["normalizedCandidate"]["sha256"]
                m["metadata"]=put(root,"metadata.json",blob(metadata))
                put(root,"intake.json",blob(m))
            # The two original polygons are disjoint. Shared edge is permitted.
            n["features"][1]["geometry"]["coordinates"]=[[[1.5,40],[2,40],[2,40.5],[1.5,40.5],[1.5,40]]]
            bind()
            r=e.inspect(root)
            self.assertTrue(r["checks"]["strictInteriorOverlapScreenPassed"])
            self.assertFalse(r["checks"]["topologyValidated"])
            self.assertFalse(r["publicationAllowed"])
            self.assertNotIn("Fixture 1",json.dumps(r))
            # Bound exhaustion cannot yield a partial pass, even for disjoint inputs.
            with patch.object(district_overlap_screen,"MAX_OVERLAP_CHECKS",1):
                with self.assertRaisesRegex(ValueError,"exceeds bound"):e.inspect(root)
            # Positive-area overlap passes the preceding hole-only gate.
            n["features"][1]["geometry"]["coordinates"]=[[[1.25,40],[2,40],[2,40.5],[1.25,40.5],[1.25,40]]]
            bind()
            self.assertTrue(district_hole_screen.review(blob(n),id_field="id",name_field="name",
                expected_sha256=m["normalizedCandidate"]["sha256"])["strictHoleScreenPassed"])
            with self.assertRaisesRegex(ValueError,"Positive-area"):e.inspect(root)
            # Parts belonging to one district must also have disjoint interiors.
            n["features"][1]["geometry"]["coordinates"]=[[[2,40],[2.5,40],[2.5,40.5],[2,40.5],[2,40]]]
            first=n["features"][0]["geometry"]["coordinates"]
            second=[[[1.25,40],[1.75,40],[1.75,40.5],[1.25,40.5],[1.25,40]]]
            n["features"][0]["geometry"]={"type":"MultiPolygon","coordinates":[first,second]}
            bind()
            with self.assertRaisesRegex(ValueError,"Positive-area"):e.inspect(root)

    def test_path_escape_and_repository_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"finance")
            m["sourceArtifact"]["filename"]="../outside";put(root,"intake.json",blob(m))
            with self.assertRaisesRegex(ValueError,"Flat private filename"):e.inspect(root)
        with self.assertRaisesRegex(ValueError,"outside repository"):e.inspect(e.ROOT)

    @unittest.skipUnless(os.name=="posix","POSIX private permissions")
    def test_private_permission_and_symlink_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.package(root,"finance")
            (root/"original.dat").chmod(0o644)
            with self.assertRaisesRegex(ValueError,"0600"):e.inspect(root)
            (root/"original.dat").chmod(0o600)
            (root/"original.dat").rename(root/"other.dat")
            (root/"original.dat").symlink_to(root/"other.dat")
            with self.assertRaisesRegex(ValueError,"symlink"):e.inspect(root)

    def test_housing_aggregate_structure_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"housing_aggregate")
            report=e.inspect(root);c=report["checks"]
            self.assertEqual((c["candidateRows"],c["missingCountRows"],c["zeroCountRows"]),(2,1,1))
            self.assertEqual(c["geographyKind"],"halifax_cma")
            for flag in ("sourceDefinitionVerified","geographyIdentityVerified","revisionHistoryVerified",
                         "cohortLinkageVerified","aggregationAllowed","forecastAllowed"):
                self.assertFalse(c[flag])
            for flag in ("sourceAccessCleared","collectionAuthorized","modelAdmissionAllowed","publicationAllowed"):
                self.assertFalse(report[flag])
            self.assertEqual(report["sourceRequestsMade"],0)
            self.assertNotIn("fixture-cma",json.dumps(report))
            self.assertNotIn("fixture row",json.dumps(report))

    def test_housing_semantic_and_temporal_rejections(self):
        from copy import deepcopy
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"housing_aggregate")
            def reject(change,message):
                bad=deepcopy(n);change(bad)
                m["normalizedCandidate"]=put(root,"candidate.json",blob(bad))
                put(root,"intake.json",blob(m))
                with self.assertRaisesRegex(ValueError,message):e.inspect(root)
            reject(lambda d:d.update(unit="permits"),"measure and unit")
            reject(lambda d:d.update(geographyKind="hrm_or_cma"),"Separate municipal")
            reject(lambda d:d.update(sourceArtifactSha256="a"*64),"not bound")
            reject(lambda d:d["observations"][1].update(periodStart="2026-01-15"),"overlap")
            reject(lambda d:d["observations"][1].update(knownAt="2026-02-01"),"availability")
            reject(lambda d:d["observations"][1].update(knownAt="2026-12-02"),"availability")
            reject(lambda d:d["observations"][1].update(count=True),"integer housing count")
            reject(lambda d:d["observations"][1].update(count=-1),"integer housing count")
            reject(lambda d:d["observations"][1].update(address="fixture private address"),"fields")
            reject(lambda d:d.update(observations=[]),"Bounded nonempty")

    def test_finance_actual_period_must_be_complete_at_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"finance")
            m["receivedOn"]="2026-03-31"
            put(root,"intake.json",blob(m))
            with self.assertRaisesRegex(ValueError,"actual period not complete"):
                e.inspect(root)
            m["receivedOn"]="2026-04-01"
            put(root,"intake.json",blob(m))
            self.assertEqual(e.inspect(root)["checks"]["arithmeticStatus"],"balances_exactly")
            m["receivedOn"]="2025-03-01"
            n["stage"]="approved_budget_candidate"
            m["normalizedCandidate"]=put(root,"candidate.json",blob(n))
            put(root,"intake.json",blob(m))
            self.assertFalse(e.inspect(root)["modelAdmissionAllowed"])
            n["stage"]="forecast_candidate"
            m["normalizedCandidate"]=put(root,"candidate.json",blob(n))
            put(root,"intake.json",blob(m))
            self.assertFalse(e.inspect(root)["publicationAllowed"])

    def test_vendor_payment_cannot_follow_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"vendor_disbursements")
            m["receivedOn"]="2025-12-31"
            put(root,"intake.json",blob(m))
            with self.assertRaisesRegex(ValueError,"payment date after private receipt"):
                e.inspect(root)
            m["receivedOn"]="2026-01-01"
            put(root,"intake.json",blob(m))
            self.assertEqual(e.inspect(root)["checks"]["candidateRows"],2)
            self.assertFalse(e.inspect(root)["collectionAuthorized"])

    def test_district_known_at_cannot_follow_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,n=self.package(root,"district")
            meta=json.loads((root/"metadata.json").read_bytes())
            for known in ("2026-12-02","2026-12-01",None):
                meta["knownAt"]=known
                m["metadata"]=put(root,"metadata.json",blob(meta))
                put(root,"intake.json",blob(m))
                if known=="2026-12-02":
                    with self.assertRaisesRegex(ValueError,"District known-at after private receipt"):
                        e.inspect(root)
                else:
                    report=e.inspect(root)
                    self.assertFalse(report["checks"]["legalEffectiveDatesVerified"])
                    self.assertFalse(report["modelAdmissionAllowed"])
