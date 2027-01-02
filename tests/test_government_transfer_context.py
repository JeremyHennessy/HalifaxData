import shutil
import tempfile
import unittest
from pathlib import Path
from government import transfer_context as t

class TransferContextTests(unittest.TestCase):
    def test_matched_windows(self):
        r=t.report()
        self.assertEqual(r["status"],"historical_context_replayed")
        self.assertEqual((r["sourceSlots"],r["numericSlots"],r["blankSlots"]),(358,268,90))
        self.assertEqual([w["reportedOnlySum"] for w in r["matchedWindows"]],
            [768289838,255345662,1634995250,802284338,260459088,1915863838,
             831431162,264849750,2021147912,883301088,275980500,2064063162])
        self.assertEqual([w["differenceFromPriorWindow"] for w in r["matchedWindows"][-3:]],
                         [51869926,11130750,42915250])
        self.assertTrue(all(w["slots"]==14 and len(w["observationIds"])==14 for w in r["matchedWindows"]))
        self.assertEqual([s["allTwelveMonthsRepresented"] for s in r["primaryFiscalSummaries"]],[True]*9+[False]*3)
        self.assertIsNone(r["currentHrmAllocation"])
        self.assertIsNone(r["netChtTotal"])
        self.assertEqual(r["actualLedgerPostings"],[])
        self.assertFalse(r["annualizationAllowed"])
        self.assertFalse(r["publicationAllowed"])
    def test_other_columns_and_forecasts(self):
        r=t.report()
        x={(s["fiscalYear"],s["program"]):s for s in r["otherColumns"]}
        self.assertEqual(x["2025-26","CHT_DEDUCTION"]["reportedOnlySum"],-768324)
        self.assertEqual(x["2025-26","CHT_REIMBURSEMENT"]["reportedOnlySum"],768324)
        self.assertEqual(x["2026-27","CHT_DEDUCTION"]["slots"],0)
        self.assertIsNone(x["2026-27","CHT_DEDUCTION"]["reportedOnlySum"])
        self.assertEqual(x["2026-27","CHT_REIMBURSEMENT"]["blankSlots"],2)
        self.assertTrue(all(s["reportedOnlySum"] is None for s in x.values() if s["program"]=="TFF"))
        self.assertEqual({m["program"]:m["numericDifferencePaymentLessForecast"] for m in r["forecastMappings"]},
                         {"EQ":0,"CHT":8937000,"CST":2901000})
        self.assertTrue(all(not m["accountingReconciliationEstablished"] and m["hrmAllocation"] is None for m in r["forecastMappings"]))
    def test_known_at(self):
        with tempfile.TemporaryDirectory() as d:
            r=t.report(Path(d),cutoff="2026-10-28")
            self.assertEqual(r["status"],"not_yet_available_at_cutoff")
            self.assertEqual(r["matchedWindows"],[])
            self.assertEqual(r["evidence"],{})
        self.assertEqual(t.report(cutoff="2026-10-29")["matchedWindows"],t.report()["matchedWindows"])
    def test_all_six_pins(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for p in t.PINS:
                (root/p).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(t.ROOT/p,root/p)
            for p in t.PINS:
                f=root/p
                raw=f.read_bytes()
                f.write_bytes(raw+b" ")
                with self.assertRaisesRegex(ValueError,"Exact retained evidence"):
                    t.report(root)
                f.write_bytes(raw)
            self.assertEqual(t.report(root)["status"],"historical_context_replayed")
