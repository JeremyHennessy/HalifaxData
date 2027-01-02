import json
from pathlib import Path
import shutil
import tempfile
import unittest
from government import school_travel_procurement as p


class SchoolTravelProcurementTests(unittest.TestCase):
    def test_exact_award_crosscheck_and_boundaries(self):
        d = p.validate()['record']
        self.assertEqual([r['portalAmountCents'] for r in d['references']], [58195000, 186411100, 172513400, 8254000])
        self.assertEqual([r['awardDateAgreement'] for r in d['references']], [False, True, True, True])
        self.assertEqual(d['references'][0]['portalAwardedOn'], '2026-06-16')
        self.assertEqual(d['references'][0]['archiveAwardedOn'], '2026-06-17')
        self.assertTrue(all(r[k] is None for r in d['references'] for k in p.NULLS))
        self.assertTrue(all(d[k] is False for k in p.FLAGS))
        self.assertEqual(d['actualLedgerPostings'], [])

    def test_tampered_record_and_archive_rejected(self):
        paths = (p.PATH, 'data/tenders/tender-index.json', 'data/tenders/publication-review.json', 'data/tenders/tenders-025.json', 'data/tenders/tenders-026.json')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in paths:
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p.ROOT / path, target)
            p.validate(root)
            for path in paths:
                target = root / path
                original = target.read_bytes()
                target.write_bytes(original + b' ')
                with self.subTest(path=path), self.assertRaises(ValueError):
                    p.validate(root)
                target.write_bytes(original)
            target = root / p.PATH
            target.unlink()
            target.symlink_to(p.ROOT / p.PATH)
            with self.assertRaisesRegex(ValueError, 'Symlink'):
                p.validate(root)


if __name__ == '__main__':
    unittest.main()
