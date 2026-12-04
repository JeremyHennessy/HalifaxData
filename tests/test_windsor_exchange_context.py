import tempfile
import unittest
from pathlib import Path
from government import windsor_exchange_context as w, city_state as state

class WindsorExchangeContextTests(unittest.TestCase):
    def test_exact_funding_and_utility_recipient(self):
        r=w.public_projection()
        d,raw=w.transcription()
        self.assertEqual(r["sourceRecordSha256"],state.digest(raw))
        self.assertEqual(r["displayedAnnouncementAmountSum"],64650000)
        self.assertFalse(r["disclosureAddedToSum"])
        self.assertEqual(d["disclosure"]["amount"],d["funding"][2]["amount"])
        self.assertEqual(d["disclosure"]["recipientPerimeter"],"halifax-water")
        self.assertEqual(d["disclosure"]["housingUnitsExpectedToBeServed"],5000)
        self.assertTrue(all(d[k] is None for k in w.UNKNOWN))
        self.assertTrue(all(d[k] is False for k in w.FLAGS))
        self.assertEqual(r["actualLedgerPostings"],[])
        self.assertEqual(r.pop("projectionId"),state.identity(r))

    def test_exact_byte_tampering_fails_closed(self):
        _,raw=w.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/w.PATH
            p.parent.mkdir(parents=True)
            for changed in (raw.replace(b'28000000',b'28000001',1),raw.replace(b'"countAsAdditionalFunding":false',b'"countAsAdditionalFunding":true'),raw.replace(b'"currentSpend":null',b'"currentSpend":0'),raw.replace(b'"modelAdmissionAllowed":false',b'"modelAdmissionAllowed":true')):
                self.assertNotEqual(changed,raw)
                p.write_bytes(changed)
                with self.assertRaises(ValueError):
                    w.public_projection(Path(tmp))
