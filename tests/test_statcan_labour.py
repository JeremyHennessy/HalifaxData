import datetime as dt
import json
import unittest
import urllib.error
from government import statcan_labour as s, statcan_labour_journal as j

def response(o):
    return json.dumps([{"status":"SUCCESS","object":{"responseStatusCode":0,"productId":s.PID,**o}}]).encode()

def fixtures():
    dims=[{"dimensionPositionId":1,"dimensionNameEn":"Geography","member":[{"memberId":12,"memberNameEn":"Halifax, Nova Scotia","classificationCode":s.GEO,"vintage":2021,"terminated":0}]},
          {"dimensionPositionId":2,"dimensionNameEn":"Labour force characteristics","member":[{"memberId":8,"memberNameEn":s.MEASURE,"terminated":0}]},
          {"dimensionPositionId":3,"dimensionNameEn":"Statistics","member":[{"memberId":1,"memberNameEn":s.STATISTIC,"terminated":0}]}]
    meta={"cubeTitleEn":s.TITLE,"frequencyCode":6,"releaseTime":"2026-11-06T08:30","dimension":dims}
    coordinate="12.8.1.0.0.0.0.0.0.0"
    info={"coordinate":coordinate,"vectorId":123456,"SeriesTitleEn":"Halifax, Nova Scotia;Unemployment rate;Estimate","frequencyCode":6,
          "scalarFactorCode":0,"decimals":1,"memberUomCode":239,"terminated":0}
    rows=[{"refPer":d,"refPerRaw":d,"refPer2":"","refPerRaw2":"","value":v/10,"releaseTime":"2026-11-06T08:30",
           "frequencyCode":6,"scalarFactorCode":0,"decimals":1,"securityLevelCode":0,"statusCode":0,"symbolCode":0} for d,v in s.REFERENCE.items()]
    return dict(zip(s.METHODS,(meta,info,{"coordinate":coordinate,"vectorId":123456,"vectorDataPoint":rows})))

class LabourScopeTests(unittest.TestCase):
    def test_scope_and_exact_mock_capture(self):
        p=s.admission(today=dt.date(2026,12,1))
        f=fixtures();calls=[]
        r,raw=s.capture(p,lambda m,b:(calls.append((m,b)),response(f[m]))[1])
        self.assertEqual(len(calls),3)
        self.assertEqual(calls[-1][1],[{"vectorId":123456,"latestN":5}])
        self.assertEqual(r["observations"][-1]["rateTenthsPercent"],54)
        self.assertEqual(r["geographyType"],"census metropolitan area")
        self.assertTrue(r["sameReleaseIndexedRowMatched"])
        self.assertIsNone(r["hrmUnemploymentRate"]);self.assertFalse(r["modelAdmissionAllowed"])
        self.assertEqual(set(raw),set(s.METHODS))
        with self.assertRaises(ValueError):s.admission(today=dt.date(2027,3,1))

    def test_mismatch_or_denial_stops_without_fallback(self):
        for stage,mutate in [(0,lambda f:f[s.METHODS[0]]["dimension"][0]["member"][0].update(classificationCode="1209034")),
                             (1,lambda f:f[s.METHODS[1]].update(memberUomCode=249)),
                             (2,lambda f:f[s.METHODS[2]]["vectorDataPoint"][0].update(value=5.61))]:
            f=fixtures();mutate(f);calls=[]
            def fetch(m,b):calls.append(m);return response(f[m])
            with self.assertRaises(ValueError):s.capture(s.policy(),fetch)
            self.assertEqual(calls,list(s.METHODS[:stage+1]))
        calls=[]
        def denied(m,b):calls.append(m);raise urllib.error.HTTPError(s.BASE+m,403,"fixture",None,None)
        with self.assertRaises(urllib.error.HTTPError):s.capture(s.policy(),denied)
        self.assertEqual(calls,[s.METHODS[0]])
        self.assertNotEqual(j.REF,"refs/heads/source-journal/statcan-population")
