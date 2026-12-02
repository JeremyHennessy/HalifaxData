import html
import unittest
from government import hrm_rental_grant_capture as g
class GrantRecord(unittest.TestCase):
    def fixture(self):
        _,p=g.policy()
        content="<main>"+"".join("<dl><dt>"+html.escape(k)+":</dt><dd>"+html.escape(v)+"</dd></dl>" for k,v in p["expectedFields"].items())+"</main>"
        return content.encode(),p
    def test_exact_fields(self):
        raw,p=self.fixture();x=g.normalize(raw,p)
        self.assertEqual(x["fields"],p["expectedFields"])
        self.assertFalse(x["fullRawResponseRetained"])
    def test_changed_amount_and_recipient_rejected(self):
        raw,p=self.fixture()
        for changed in (raw.replace(b"1,200,000",b"1,300,000"),raw.replace(b"Halifax Regional Municipality</dd>",b"Other recipient</dd>")):
            with self.assertRaises(g.Reject):g.normalize(changed,p)
    def test_duplicate_and_hidden_record_rejected(self):
        raw,p=self.fixture()
        with self.assertRaises(g.Reject):g.normalize(raw+raw,p)
        with self.assertRaises(g.Reject):g.normalize(b"<script>"+raw+b"</script>",p)
    def test_scope(self):
        raw,p=g.policy();self.assertEqual(p["maxRequests"],1);self.assertFalse(p["recurring"])
        self.assertEqual(g.encode(p),raw)
