import unittest
from government import bcsf_allocation_capture as c
class AllocationParser(unittest.TestCase):
    def test_exact_header_and_hold(self):
        with self.assertRaisesRegex(ValueError,"document_identity"):c.normalize_text("not a schedule")
        with self.assertRaisesRegex(ValueError,"row_count_identity"):c.normalize_text("BCSF Community stream 2026-27 Allocations\nMunicipality Allocation\nHalifax Regional Municipality   $ 29,374,819.65")
    def test_synthetic_arithmetic_fixture(self):
        # A fixture with the required actual displayed Halifax/total values;
        # other rows deliberately synthetic. Never admitted as source evidence.
        total=6238565562-2937481965
        n=48;part,rem=divmod(total,n)
        def val(x):return f"{x//100:,}.{x%100:02d}"
        rows=[f"Fixture municipality {i+1}   $ {val(part+(1 if i<rem else 0))}" for i in range(n)]
        rows.insert(1,"Halifax Regional Municipality   $ 29,374,819.65")
        s="BCSF Community stream 2026-27 Allocations\nMunicipality Allocation\n"+"\n".join(rows)+"\nTotal   $ 62,385,655.62"
        p=c.normalize_text(s)
        self.assertEqual(p["sourceDollarCents"],2937481965);self.assertIsNone(p["availableFunds"]);self.assertFalse(p["modelAdmissionAllowed"])
        with self.assertRaisesRegex(ValueError,"allocation_sum_mismatch"):c.normalize_text(s.replace(val(part+1),val(part+2),1))
    def test_policy_and_no_retry(self):
        scope,p=c.admit();self.assertFalse(p["commercialReuseAuthorized"]);self.assertEqual(c.inspect({"scope.json":scope},scope),"unused")
