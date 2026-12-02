import copy
import datetime as dt
import json
import unittest
from government import eccc_climate_capture as c

def sample():
    p={"ID":"8202251.2025-01-01","CLIMATE_IDENTIFIER":"8202251","STATION_NAME":"HALIFAX STANFIELD INT'L A",
       "PROVINCE_CODE":"NS","STN_ID":99999,"SOURCE":None,"LOCAL_DATE":"2025-01-01",
       "LOCAL_YEAR":2025,"LOCAL_MONTH":1,"LOCAL_DAY":1}
    for k in c.FIELDS:p[k]=None;p[k+"_FLAG"]=None
    p.update(MIN_TEMPERATURE=-1.2,MAX_TEMPERATURE=1.5,MEAN_TEMPERATURE=0.1,TOTAL_PRECIPITATION=0.0,TOTAL_SNOW=0.0)
    return {"type":"FeatureCollection","features":[{"type":"Feature","geometry":{"type":"Point","coordinates":[-63.51,44.88]},"properties":p}],"numberMatched":1,"numberReturned":1,"links":[]}
def raw(x):return json.dumps(x).encode()
class TestClimate(unittest.TestCase):
    def test_scope_and_retained_hold_check(self):
        p,policy=c.admit(today=dt.date(2026,12,2))
        self.assertEqual(policy["maxRequests"],1)
        self.assertFalse(policy["recurring"])
        with self.assertRaises(ValueError):c.admit(today=dt.date(2026,12,9))
    def test_partial_and_exact_zero(self):
        r=c.normalize(raw(sample()))
        self.assertEqual(r["returnedDays"],1)
        self.assertEqual(len(r["missingDates"]),364)
        self.assertEqual(r["freezeThawDaysWithinUnflaggedCoverage"],1)
        self.assertEqual(r["unflaggedPrecipitationSubtotalMm"],"0.0")
        self.assertIsNone(r["annualPrecipitationMm"])
        self.assertFalse(r["districtJoinVerified"])
    def test_flagged_values_are_preserved_not_aggregated(self):
        x=sample();p=x["features"][0]["properties"];p["TOTAL_PRECIPITATION_FLAG"]="T";p["MIN_TEMPERATURE_FLAG"]="E"
        r=c.normalize(raw(x))
        self.assertEqual(r["rows"][0]["measures"]["TOTAL_PRECIPITATION"]["flag"],"T")
        self.assertIsNone(r["unflaggedPrecipitationSubtotalMm"])
        self.assertEqual(r["freezeThawCoveredDays"],0)
    def test_wrong_scope_and_truncation_fail_closed(self):
        for key,val in [("CLIMATE_IDENTIFIER","8202250"),("LOCAL_YEAR",2024),("STN_ID","99999"),("MIN_TEMPERATURE",500),("TOTAL_PRECIPITATION",-1),("TOTAL_PRECIPITATION_FLAG",123),("surprise","bad")]:
            x=sample();x["features"][0]["properties"][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):c.normalize(raw(x))
        for change in [{"numberMatched":2},{"links":[{"rel":"next"}]},{"numberReturned":2}]:
            with self.assertRaises(ValueError):c.normalize(raw({**sample(),**change}))
        x=sample();x["features"].append(copy.deepcopy(x["features"][0]));x.update(numberMatched=2,numberReturned=2)
        with self.assertRaises(ValueError):c.normalize(raw(x))
    def test_journal_replay_requires_exact_raw_and_projection(self):
        scope,_=c.policy()
        res=c.encode({"attemptId":"000001","scopeSha256":c.digest(scope),"requestURL":c.URL,"maxRequests":1,"sourceCommit":"a"*40})
        body=raw(sample());proj=c.normalize(body)
        outcome=c.encode({"reservationSha256":c.digest(res),"sourceRequests":1,"status":"captured_candidate","rawSha256":c.digest(body),
                          "projectionSha256":c.digest(c.encode(proj)),"returnedDays":1})
        files={"scope.json":scope,"attempts/000001/reservation.json":res}
        self.assertEqual(c.inspect({"scope.json":scope},scope),"unused")
        self.assertEqual(c.inspect(files,scope),"pending")
        files.update({"attempts/000001/outcome.json":outcome,"raw/"+c.digest(body)+".json":body})
        self.assertEqual(c.inspect(files,scope),"captured_candidate")
        files["raw/"+c.digest(body)+".json"]=raw({"unexpected":1})
        with self.assertRaises(ValueError):c.inspect(files,scope)

if __name__=="__main__":unittest.main()
