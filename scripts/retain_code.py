"""Retain up to seven previous public code bundles, never data or private files."""
import json,pathlib,sys,os,time,re,urllib.request,urllib.parse,urllib.error
from code_bundles import validate_release,MAX_RELEASES,digest
from workbench_retention import allowed_path,retain_workbenches
BASE='https://jeremyhennessy.github.io/HalifaxData/'
class NoRetentionRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise ValueError('Retention redirects are not allowed')
def read_public(url,limit):
    if not url.startswith(BASE):raise ValueError('Unexpected retention origin')
    request=urllib.request.Request(url,headers={'Cache-Control':'no-cache','User-Agent':'HalifaxData-release-retention'})
    with urllib.request.build_opener(NoRetentionRedirects()).open(request,timeout=30) as response:
        if not response.geturl().startswith(BASE):raise ValueError('Unexpected retention redirect')
        body=response.read(limit+1)
    if len(body)>limit:raise ValueError('Retained public response exceeds limit')
    return body
def one_transient_retention_retry(fetch=read_public, *, sleep=time.sleep):
    """One shared retry budget for the whole own-site code-retention operation.

    Only a 503 at an unchanged, whitelisted public code/manifest URL qualifies.
    Never applies to municipal data collection. Explicit Retry-After values
    outside the short numeric wait budget stop the operation.
    """
    used=False
    def bounded(url,limit):
        nonlocal used
        path=url.removeprefix(BASE)
        allowed=url.startswith(BASE) and (
            re.fullmatch(r'release\.json\?retention=[a-f0-9]{1,64}',path) is not None or
            re.fullmatch(r'code/[a-f0-9]{64}/app/[a-z0-9-]+\.(?:js|css)',path) is not None or allowed_path(path))
        if not allowed:raise ValueError('Unexpected own-site code-retention path')
        try:
            return fetch(url,limit)
        except urllib.error.HTTPError as error:
            if used or error.code!=503 or error.geturl()!=url:
                raise
            header=error.headers.get('Retry-After') if error.headers is not None else None
            if header is None:
                wait=1
            elif re.fullmatch(r'[0-9]{1,2}',header.strip()) and int(header.strip())<=5:
                wait=max(1,int(header.strip()))
            else:
                raise
            used=True
            error.close()
            print('Own-site code retention: one bounded retry after HTTP 503',file=sys.stderr)
            sleep(wait)
            return fetch(url,limit)
    return bounded

def retain(root,fetch=read_public):
    nonce=os.environ.get('GITHUB_SHA') or str(time.time_ns())
    manifest=json.loads(fetch(BASE+'release.json?retention='+nonce,2000000));entries=manifest.get('codeReleases',[])
    if not isinstance(entries,list) or len(entries)>MAX_RELEASES:raise ValueError('Invalid prior code retention manifest')
    destination=root/'retained-code';destination.mkdir(exist_ok=True);seen=set();total=0
    for entry in entries:
        validate_release(entry)
        if entry['id'] in seen:raise ValueError('Duplicate retained release')
        seen.add(entry['id'])
        for name,sha in entry['files'].items():
            relative=f"code/{entry['id']}/{name}"
            if manifest['files'].get(relative)!=sha:raise ValueError('Code file not in prior verified release')
            body=fetch(BASE+relative,512000);total+=len(body)
            if total>32000000 or digest(body)!=sha:raise ValueError('Prior code checksum or size mismatch')
            target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(body)
    retain_workbenches(root,manifest,fetch,BASE)
    (destination/'manifest.json').write_text(json.dumps(entries,indent=2)+'\n')
    return len(entries)
if __name__=='__main__':print('Retained prior code-only bundles:',retain(pathlib.Path(__file__).resolve().parents[1],one_transient_retention_retry()))
