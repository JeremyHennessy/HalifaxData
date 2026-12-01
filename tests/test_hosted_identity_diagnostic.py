import hashlib
import json
import pathlib
import sys
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from code_bundles import bundle_id
from hosted_identity_diagnostic import verify_manifest, BASE

def sha(b):return hashlib.sha256(b).hexdigest()

class HostedDiagnostic(unittest.TestCase):
    def fixture(self):
        names={"app/main.js":sha(b"code")}
        bundle=bundle_id(names)
        code={"code/"+bundle+"/app/main.js":sha(b"code")}
        other={"index.html":b"page","data/foundation.json":b"public facts"}
        doc={"sourceCommitSha":"a"*40,"codeReleases":[{"id":bundle,"files":names}],
             "files":{**code,**{p:sha(b) for p,b in other.items()}}}
        return doc,code,other
    def test_all_listed_hashes_and_coherent_manifest(self):
        doc,code,other=self.fixture()
        raw=json.dumps(doc).encode()
        calls=[]
        def fetch(url,limit):
            calls.append(url)
            p=url.removeprefix(BASE).split("?")[0]
            return raw if p=="release.json" else other[p]
        r=verify_manifest(raw,code,fetch,set(other),"b"*40)
        self.assertEqual(r["verifiedPublicAssets"],3)
        self.assertEqual(r["verifiedCodeAssets"],1)
        self.assertEqual(r["sourceCommitSha"],"a"*40)
        self.assertEqual(len(calls),3)
        self.assertFalse(r["browserRenderingVerified"])
    def test_unknown_paths_rejected_before_dispatch(self):
        doc,code,other=self.fixture();doc["files"]["data/private.json"]="f"*64
        calls=[]
        def fetch(*args):calls.append(args);return b""
        with self.assertRaisesRegex(ValueError,"Unknown non-code path"):
            verify_manifest(json.dumps(doc).encode(),code,fetch,set(other),"b"*40)
        self.assertEqual(calls,[])
    def test_bad_asset_or_changed_manifest_fails(self):
        doc,code,other=self.fixture();raw=json.dumps(doc).encode()
        with self.assertRaisesRegex(ValueError,"checksum mismatch"):
            verify_manifest(raw,code,lambda *_:b"wrong",set(other),"b"*40)
        def fetch(url,limit):
            p=url.removeprefix(BASE).split("?")[0]
            return b"changed" if p=="release.json" else other[p]
        with self.assertRaisesRegex(ValueError,"manifest changed"):
            verify_manifest(raw,code,fetch,set(other),"b"*40)
    def test_missing_verified_code_rejected(self):
        doc,code,other=self.fixture()
        with self.assertRaisesRegex(ValueError,"Retention did not verify"):
            verify_manifest(json.dumps(doc).encode(),{},lambda *_:b"",set(other),"b"*40)
if __name__=="__main__":unittest.main()
