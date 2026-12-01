"""Diagnostic-branch-only, one bounded read-only verification of the project's public site.

This does not modify production, clear a government source hold, run a collector,
or certify browser rendering. The original retention function is reused as-is.
"""
import hashlib
import json
import os
from pathlib import Path
import re
from code_bundles import validate_release, MAX_RELEASES

BASE = "https://jeremyhennessy.github.io/HalifaxData/"
HEAD = "diagnostic/hosted-identity-20261201"
MAX_NON_CODE_BYTES = 32_000_000
MAX_FILE_BYTES = 2_000_000
MAX_ALL_FILES = 600
KNOWN_PUBLIC_PATHS = Path(__file__).with_name("hosted-diagnostic-public-paths.json")

def need(ok, message):
    if not ok:
        raise ValueError(message)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def decode(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, "Duplicate manifest key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)

def verify_manifest(raw, verified_code, fetch, allowed, nonce):
    need(type(raw) is bytes and len(raw)<=MAX_FILE_BYTES, "Bounded manifest bytes required")
    need(type(nonce) is str and re.fullmatch(r"[0-9a-f]{40}",nonce) is not None,
         "Exact diagnostic commit nonce required")
    manifest=decode(raw)
    source=manifest.get("sourceCommitSha")
    need(type(source) is str and re.fullmatch(r"[0-9a-f]{40}",source) is not None,
         "Missing exact hosted source identity")
    entries=manifest.get("codeReleases")
    need(isinstance(entries,list) and 1<=len(entries)<=MAX_RELEASES,"Unexpected code release count")
    files=manifest.get("files")
    need(isinstance(files,dict) and 0<len(files)<=MAX_ALL_FILES and "index.html" in files and
         "data/foundation.json" in files,"Unexpected public manifest shape")
    need(all(type(h) is str and re.fullmatch(r"[0-9a-f]{64}",h) is not None
             for h in files.values()), "Unexpected file digest")
    code={}
    for entry in entries:
        validate_release(entry)
        for name,h in entry["files"].items():
            path="code/"+entry["id"]+"/"+name
            need(path not in code and files.get(path)==h,"Invalid or duplicate code manifest path")
            code[path]=h
    need({p for p in files if p.startswith("code/")}==set(code) and
         verified_code==code,"Retention did not verify the exact listed code assets")
    remaining=sorted(set(files)-set(code))
    # Reject the entire manifest before any additional request if a path is not
    # known from the separately verified public-site artifact. No path inference.
    need(set(remaining)<=set(allowed),"Unknown non-code path; review required before request")
    total=0
    for path in remaining:
        body=fetch(BASE+path+"?identity="+nonce,MAX_FILE_BYTES)
        need(type(body) is bytes and len(body)<=MAX_FILE_BYTES,"Oversized asset")
        total+=len(body)
        need(total<=MAX_NON_CODE_BYTES,"Diagnostic byte budget exceeded")
        need(digest(body)==files[path],"Hosted public asset checksum mismatch: "+path)
    final=fetch(BASE+"release.json?identity-end="+nonce,MAX_FILE_BYTES)
    need(final==raw,"Hosted manifest changed during observation; no coherent identity claim")
    return {"classification":"observed_hosted_manifest_and_all_listed_assets",
            "sourceCommitSha":source,"manifestSha256":digest(raw),
            "verifiedCodeAssets":len(code),"verifiedOtherAssets":len(remaining),
            "verifiedPublicAssets":len(files),"otherAssetBytes":total,
            "sameManifestAtEnd":True,"browserRenderingVerified":False,
            "historicalFailureCauseEstablished":False,"productionWritePerformed":False,
            "governmentSourceCollectionAuthorized":False}

def run(root, retain, fetch):
    need(os.environ.get("GITHUB_EVENT_NAME")=="pull_request" and
         os.environ.get("GITHUB_HEAD_REF")==HEAD,"Diagnostic must not run in a production workflow")
    nonce=os.environ.get("GITHUB_SHA","")
    need(re.fullmatch(r"[0-9a-f]{40}",nonce) is not None,"Missing diagnostic checkout identity")
    allow=decode(KNOWN_PUBLIC_PATHS.read_bytes())
    need(type(allow) is list and len(allow)==len(set(allow))==152,"Unexpected reviewed diagnostic path set")
    seen={}; manifest=[]
    def capture(url,limit):
        raw=fetch(url,limit)
        path=url.removeprefix(BASE).split("?",1)[0]
        if path=="release.json":
            need(not manifest,"Unexpected second retention manifest")
            manifest.append(raw)
        else:
            need(path not in seen,"Unexpected duplicate code request")
            seen[path]=digest(raw)
        return raw
    count=retain(root,capture)
    need(len(manifest)==1,"No retention manifest captured")
    report=verify_manifest(manifest[0],seen,fetch,allow,nonce)
    # This is already verified public manifest data, not source or private state.
    target=root/"artifacts"/"browser"/"hosted-manifest.json"
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(manifest[0])
    print("Retained prior code-only bundles:",count)
    print("HOSTED_IDENTITY_DIAGNOSTIC",json.dumps(report,sort_keys=True))
    return report
