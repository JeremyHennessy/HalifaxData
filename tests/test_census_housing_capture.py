import csv,io,unittest,zipfile
from government import census_housing_capture as c

def landing(href):
    return f'<table><tr><td>Census subdivisions (CSDs) - Nova Scotia only</td><td><a href="{href.replace("&","&amp;")}">CSV (comma-separated values)</a></td></tr></table>'.encode()

def archive(change=False):
    s=io.StringIO(newline="")
    w=csv.writer(s);head=list(c.HEADER)+["C1_COUNT_TOTAL","SYMBOL","C2_COUNT_MEN+","SYMBOL","C3_COUNT_WOMEN+","SYMBOL","C10_RATE_TOTAL","SYMBOL"]
    w.writerow(head)
    for i in range(1,1001):
        label,value=c.TARGETS.get(i,("Synthetic fixture "+str(i),0))
        w.writerow(["2021",c.DGUID,"1209034","Census subdivision","Halifax","2","3","00000",str(i),label,"",str(value+1 if change and i==4 else value),"","","","","","",""])
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:z.writestr("fixture.csv",s.getvalue())
    return buf.getvalue()

class Capture(unittest.TestCase):
    def test_exact_link(self):
        u="https://www12.statcan.gc.ca"+c.PREFIX+"download-telecharger/GetFile.cfm?Lang=E&FILETYPE=CSV&GEONO=018"
        self.assertEqual(c.resolve_link(landing(u)),u)
        for bad in (u.replace("018","019"),u.replace("www12.statcan.gc.ca","example.org"),u.replace("GetFile","comp/GetFile")):
            with self.assertRaises(c.Rejected):c.resolve_link(landing(bad))
    def test_archive(self):
        p=c.archive_rows(archive())
        self.assertEqual(len(p["rows"]),1000)
        self.assertEqual(p["rows"][3]["countTotal"],"200473")
        self.assertFalse(p["modelAdmissionAllowed"])
        with self.assertRaisesRegex(c.Rejected,"census_count_crosscheck"):c.archive_rows(archive(True))
    def test_archive_traversal(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr("../x.csv","data")
        with self.assertRaises(c.Rejected):c.archive_rows(b.getvalue())
    def test_policy_and_unused(self):
        scope,p=c.admit(today=c.state.date("2026-12-02"))
        self.assertEqual(c.inspect({"scope.json":scope},scope),"unused")
        self.assertFalse(p["recurring"])
