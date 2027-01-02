"""Offline sensitivity only: one-at-a-time attempts, immediate cumulative feedback."""
import hashlib, json, sys, zipfile

COMMIT = '80152bde6362f0683b273f026afe65b0bee10d62'
ARCHIVE_SHA = '7909342ec6af2e5a07026004259b468d70865843674fc190cf4420fed6eca5b6'
RESULT = '31feb96109e0cd31ed03dc530f3f15fdaac4345f5c24abd238a21b5025193807'
FLOORS = (2500,5000,7500,10000)
RATES = (0,2500,5000,7500,10000)
CAPS = (0,1,3,20)

def evaluate(p):
    if p['resultId'] != RESULT or p['canonicalAdoption'] or p['actualOutcomes'] is not None:
        raise ValueError('unexpected recovery identity or scope')
    rows=[]
    for world, w in sorted(p['worlds'].items()):
        for floor in FLOORS:
            for rate in RATES:
                for cap in CAPS:
                    fixed_cost=staged_cost=0
                    outcomes=[]
                    for row in w['rows']:
                        failed=row['failedCohort']
                        unit, rem=divmod(row['fullAllocationCents'],failed)
                        if rem: raise ValueError('nonintegral unit cost')
                        n=(10000+floor-1)//floor
                        fixed=n if min(cap,failed)>=n else 0
                        # Outcome observed only after each increment. Never exceed the precommitted bound.
                        staged=0
                        while staged<fixed:
                            staged+=1
                            if staged*rate//10000>=1: break
                        f=fixed*rate//10000; s=staged*rate//10000
                        oracle=next((k for k in range(1,fixed+1) if k*rate>=10000),fixed)
                        assert staged==oracle and staged<=fixed<=failed and (f>=1)==(s>=1)
                        assert rate<floor or fixed==0 or s>=1
                        fixed_cost+=fixed*unit; staged_cost+=staged*unit
                        outcomes.append(dict(program=row['program'],fixedAttempts=fixed,stagedAttempts=staged,fixedCompleted=f,stagedCompleted=s))
                    assert staged_cost<=fixed_cost
                    rows.append(dict(world=world,floorBp=floor,rateBp=rate,cap=cap,fixedCostCents=fixed_cost,stagedCostCents=staged_cost,outcomes=outcomes))
    return rows

def main(path):
    with open(path,'rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=ARCHIVE_SHA: raise ValueError('archive mismatch')
    with zipfile.ZipFile(path) as z:
        manifest=json.loads(z.read('release.json'))
        if manifest['sourceCommitSha']!=COMMIT: raise ValueError('commit mismatch')
        name='workbench/'+manifest['workbench']['id']+'/cityos/public-context.js'
        raw=z.read(name)
        if hashlib.sha256(raw).hexdigest()!=manifest['files'][name]: raise ValueError('asset mismatch')
        p=json.loads(raw.decode().removeprefix('export default ').strip().removesuffix(';'))
        # Find the uniquely named aggregate without relying on unrelated context keys.
        def find(v):
            if isinstance(v,dict):
                if v.get('schemaVersion')=='public-service-recovery-v1': yield v
                else:
                    for x in v.values(): yield from find(x)
            elif isinstance(v,list):
                for x in v: yield from find(x)
        found=list(find(p))
        if len(found)!=1: raise ValueError('ambiguous aggregate')
        rows=evaluate(found[0])
    print(json.dumps({'classification':'conditional_offline_preflight_not_persistent_decision','sourceCommit':COMMIT,'resultId':RESULT,'fixtures':rows},sort_keys=True,separators=(',',':')))

if __name__=='__main__': main(sys.argv[1])
