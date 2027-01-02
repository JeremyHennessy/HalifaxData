"""Offline transport fixtures; never contact the public site or a publisher."""
import io
import json
import pathlib
import sys
import tempfile
import unittest
import urllib.error
from email.message import Message

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from retain_code import BASE,one_transient_retention_retry,retain
from code_bundles import digest,bundle_id

MANIFEST=BASE+'release.json?retention='+'a'*40
CODE=BASE+'code/'+'b'*64+'/app/main.js'
def error(url,code,header=None):
    headers=Message()
    if header is not None:headers['Retry-After']=header
    return urllib.error.HTTPError(url,code,'fixture',headers,io.BytesIO())

class RetentionRetry(unittest.TestCase):
    def test_one_retry_same_request_and_limit(self):
        calls=[];waits=[]
        def fetch(url,limit):
            calls.append((url,limit))
            if len(calls)==1:raise error(url,503,'2')
            return b'verified by caller'
        wrapped=one_transient_retention_retry(fetch,sleep=waits.append)
        self.assertEqual(wrapped(CODE,512000),b'verified by caller')
        self.assertEqual(calls,[(CODE,512000),(CODE,512000)])
        self.assertEqual(waits,[2])

    def test_retry_budget_shared_across_manifest_and_assets(self):
        calls=[];waits=[]
        def fetch(url,limit):
            calls.append((url,limit))
            if len(calls) in (1,3):raise error(url,503)
            return b'bytes'
        wrapped=one_transient_retention_retry(fetch,sleep=waits.append)
        wrapped(MANIFEST,2000000)
        with self.assertRaises(urllib.error.HTTPError):wrapped(CODE,512000)
        self.assertEqual(len(calls),3);self.assertEqual(waits,[1])

    def test_second_failure_stops(self):
        calls=[];waits=[]
        def fetch(url,limit):
            calls.append(url);raise error(url,503)
        wrapped=one_transient_retention_retry(fetch,sleep=waits.append)
        with self.assertRaises(urllib.error.HTTPError):wrapped(CODE,512000)
        self.assertEqual(calls,[CODE,CODE]);self.assertEqual(waits,[1])

    def test_no_retry_for_denials_redirects_long_wait_or_different_url(self):
        for code,header,target in [(403,None,CODE),(429,None,CODE),(404,None,CODE),
            (500,None,CODE),(503,'6',CODE),(503,'120',CODE),
            (503,'Tue, 01 Dec 2026 15:00:00 GMT',CODE),
            (503,'invalid',CODE),(503,None,BASE+'another')]:
            with self.subTest(code=code,header=header,target=target):
                calls=[];waits=[]
                def fetch(url,limit):
                    calls.append(url);raise error(target,code,header)
                with self.assertRaises(urllib.error.HTTPError):
                    one_transient_retention_retry(fetch,sleep=waits.append)(CODE,512000)
                self.assertEqual(calls,[CODE]);self.assertEqual(waits,[])
        calls=[];waits=[]
        def blocked(url,limit):
            calls.append(url);raise ValueError('redirect or size failure')
        with self.assertRaises(ValueError):one_transient_retention_retry(blocked,sleep=waits.append)(CODE,512000)
        self.assertEqual(calls,[CODE]);self.assertEqual(waits,[])

    def test_only_exact_own_site_code_or_manifest_paths(self):
        calls=[]
        def fetch(url,limit):calls.append(url);return b'bytes'
        wrapped=one_transient_retention_retry(fetch,sleep=lambda _:None)
        for url in [BASE+'data/private.json',BASE+'../other',
                    BASE+'code/'+'b'*64+'/app/main.js?other=1',
                    'https://example.com/code/app/main.js']:
            with self.assertRaisesRegex(ValueError,'Unexpected own-site'):wrapped(url,512000)
        self.assertEqual(calls,[])

    def test_retry_does_not_override_content_hash_gate(self):
        good=b'original verified code';files={'app/main.js':digest(good)}
        ident=bundle_id(files);relative='code/'+ident+'/app/main.js'
        manifest=json.dumps({'codeReleases':[{'id':ident,'files':files}],
                             'files':{relative:digest(good)}}).encode()
        for response,passes in [(good,True),(b'altered code',False)]:
            with self.subTest(passes=passes),tempfile.TemporaryDirectory() as tmp:
                calls=[];waits=[]
                def fetch(url,limit):
                    calls.append(url)
                    if '/release.json?' in url:return manifest
                    if len(calls)==2:raise error(url,503)
                    return response
                root=pathlib.Path(tmp)
                wrapped=one_transient_retention_retry(fetch,sleep=waits.append)
                if passes:
                    self.assertEqual(retain(root,wrapped),1)
                    self.assertEqual((root/'retained-code'/relative).read_bytes(),good)
                else:
                    with self.assertRaisesRegex(ValueError,'checksum'):retain(root,wrapped)
                    self.assertFalse((root/'retained-code'/'manifest.json').exists())
                self.assertEqual(len(calls),3);self.assertEqual(calls[1],calls[2]);self.assertEqual(waits,[1])
