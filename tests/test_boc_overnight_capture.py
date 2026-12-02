import copy
import json
import unittest
from government import boc_overnight_capture as b
def fixture():
    return {"terms":{"url":b.TERMS},"seriesDetail":{"V39079":{"label":"Target for the overnight rate","description":"Business daily",
        "dimension":{"key":"d","name":"Date"},"dateFormat":"daily","metadata":{"unit":"Percent","frequency":"Business daily","unit_symbol":"%"}}},
        "observations":[{"d":"2025-01-03","V39079":{"v":"3.25"}},{"d":"2025-01-02","V39079":{"v":"3.25"}}]}
class TestValet(unittest.TestCase):
    def test_scope_and_valid_fixture(self):
        b.admit(today=b.dt.date(2026,12,2))
        x=b.normalize(b.encode(fixture()))
        self.assertEqual(x["reportedDays"],2)
        self.assertEqual([v["observationDate"] for v in x["observations"]],["2025-01-02","2025-01-03"])
        self.assertIsNone(x["municipalBorrowingRate"])
        self.assertFalse(x["actualLedgerEligible"])
        self.assertIn("2025-01-01",x["unreportedWeekdays"])
    def test_fail_closed(self):
        for key,val,code in [("terms",{"url":"https://example.org"},"terms_identity"),("seriesDetail",{},"series_identity"),("observations",[],"observation_count")]:
            a=fixture();a[key]=val
            with self.assertRaisesRegex(b.Rejected,code):b.normalize(b.encode(a))
        for date,value,code in [("2025-01-04","3.25","date_scope_or_duplicate"),("2026-01-02","3.25","date_identity"),("2025-01-02","NaN","rate_representation"),("2025-01-02","3.25","date_scope_or_duplicate")]:
            a=fixture()
            if code=="date_scope_or_duplicate" and date=="2025-01-02":a["observations"].append(copy.deepcopy(a["observations"][-1]))
            else:a["observations"][0]={"d":date,"V39079":{"v":value}}
            with self.assertRaisesRegex(b.Rejected,code):b.normalize(b.encode(a))
    def test_invalid_json(self):
        with self.assertRaisesRegex(b.Rejected,"duplicate_json_key"):b.normalize(b'{"terms":{},"terms":{}}')
    def test_pending_and_held(self):
        raw,p=b.policy();files={"scope.json":raw}
        self.assertEqual(b.inspect(files,raw),"unused")
        r=b.encode({"schemaVersion":"boc-reservation-v1","attemptId":"000001","scopeSha256":b.state.digest(raw),
            "sourceCommit":"1"*40,"reservedAt":"2026-12-02T10:00:00+00:00","requestURL":b.URL,"maxRequests":1,"workflowRunId":"test"})
        files[b.RES]=r
        self.assertEqual(b.inspect(files,raw),"pending")
        o={"schemaVersion":"boc-outcome-v1","reservationSha256":b.state.digest(r),"finishedAt":"2026-12-02T10:00:01+00:00",
           "status":"held","sourceRequests":1,"httpStatus":200,"failureCode":"metadata_schema","failureType":"Rejected","rawSha256":"2"*64,
           "rawBytes":100,"rawRetained":False,"projectionSha256":None,"observations":0,"applicationPublicationAllowed":False,"modelAdmissionAllowed":False}
        files[b.OUT]=b.encode(o);self.assertEqual(b.inspect(files,raw),"held")
        files["raw/"+o["rawSha256"]+".json"]=b"not admitted"
        with self.assertRaises(ValueError):b.inspect(files,raw)
