import copy
import json
import unittest
from government import statcan_population as s

def response(obj):
    return json.dumps([{"status":"SUCCESS","object":{"responseStatusCode":0,"productId":s.PID,**obj}}]).encode()

def fixtures():
    meta={"cubeTitleEn":s.TITLE,"frequencyCode":12,"releaseTime":"2026-01-14T08:30",
          "dimension":[{"dimensionPositionId":1,"dimensionNameEn":"Geography",
            "member":[{"memberId":123,"memberNameEn":"Halifax (RGM), Nova Scotia","classificationCode":s.GEO,"vintage":2021,"terminated":0}]}]}
    coordinate="123.0.0.0.0.0.0.0.0.0"
    series={"coordinate":coordinate,"vectorId":123456,"SeriesTitleEn":"Halifax (RGM), Nova Scotia","frequencyCode":12,
            "scalarFactorCode":0,"decimals":0,"memberUomCode":249,"terminated":0}
    points=[{"refPer":f"{y}-01-01","refPerRaw":f"{y}-07-01","refPer2":"","refPerRaw2":"","value":v,
             "releaseTime":"2026-01-14T08:30","frequencyCode":12,"scalarFactorCode":0,"decimals":0,
             "securityLevelCode":0,"statusCode":0,"symbolCode":1 if y==2025 else 0} for y,v in s.PUBLISHED_2026_01_14.items()]
    data={"coordinate":coordinate,"vectorId":123456,"vectorDataPoint":points}
    return dict(zip(s.METHODS,(meta,series,data)))

class StatcanPopulationTests(unittest.TestCase):
    def test_verified_scope_and_exact_mock_capture(self):
        import datetime
        p=s.admission(today=datetime.date(2026,12,1))
        self.assertFalse(p["legacyHistoryComplete"])
        f=fixtures();calls=[]
        def fetch(m,b):calls.append((m,b));return response(f[m])
        r,raw=s.capture(p,fetch)
        self.assertEqual(len(calls),3)
        self.assertEqual(calls[-1][1],[{"vectorId":123456,"latestN":5}])
        self.assertEqual(r["observations"][-1]["persons"],516822)
        self.assertTrue(r["sameReleaseIndexedRowMatched"])
        self.assertIsNone(r["currentPopulation"]);self.assertFalse(r["modelAdmissionAllowed"])
        self.assertEqual(set(raw),set(s.METHODS))
        with self.assertRaisesRegex(ValueError,"fresh automated review"):s.admission(today=datetime.date(2027,3,1))

    def test_geography_unit_suppression_and_same_release_mismatch_fail_closed(self):
        for stage,mutate in [(0,lambda f:f[s.METHODS[0]]["dimension"][0]["member"][0].update(vintage=2016)),
                             (1,lambda f:f[s.METHODS[1]].update(memberUomCode=239)),
                             (2,lambda f:f[s.METHODS[2]]["vectorDataPoint"][0].update(securityLevelCode=1)),
                             (2,lambda f:f[s.METHODS[2]]["vectorDataPoint"][0].update(value=123))]:
            f=fixtures();mutate(f);calls=[]
            def fetch(m,b):calls.append(m);return response(f[m])
            with self.assertRaises(ValueError):s.capture(s.policy(),fetch)
            self.assertEqual(calls,list(s.METHODS[:stage+1]))

    def test_no_retry_after_denial_or_unexpected_response(self):
        import urllib.error
        calls=[]
        def denied(m,b):calls.append(m);raise urllib.error.HTTPError(s.BASE+m,403,"denied",None,None)
        with self.assertRaises(urllib.error.HTTPError):s.capture(s.policy(),denied)
        self.assertEqual(calls,[s.METHODS[0]])
        with self.assertRaises(ValueError):s.metadata(b'[{"status":"SUCCESS","status":"FAILED"}]')
        with self.assertRaises(urllib.error.HTTPError):
            s.NoRedirect().redirect_request(__import__("urllib.request",fromlist=["Request"]).Request(s.BASE+s.METHODS[0]),None,302,"",None,"https://example.com")
