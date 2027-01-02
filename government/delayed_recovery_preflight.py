"""Offline bounded recovery timing study; not a persistent or empirical decision."""
import hashlib, json, sys, zipfile

COMMIT = '80152bde6362f0683b273f026afe65b0bee10d62'
ARCHIVE = '7909342ec6af2e5a07026004259b468d70865843674fc190cf4420fed6eca5b6'
RESULT = '31feb96109e0cd31ed03dc530f3f15fdaac4345f5c24abd238a21b5025193807'


def run(n, rate, phase, lag, deadline, window):
    # One launch per tick; results mature after lag ticks. No launch that cannot mature by deadline.
    pending, launched, completed = [], 0, 0
    for tick in range(deadline + 1):
        due = [i for t, i in pending if t == tick]
        pending = [(t, i) for t, i in pending if t != tick]
        completed += sum((i*rate+phase)//10000-((i-1)*rate+phase)//10000 for i in due)
        if launched < n and tick+lag <= deadline and len(pending)<window and (window==n or completed==0):
            launched += 1
            pending.append((tick+lag, launched))
    assert not pending and 0 <= completed <= launched <= n
    return launched, completed


def evaluate(p):
    assert p['resultId']==RESULT and p['canonicalAdoption'] is False and p['actualOutcomes'] is None
    rows=[]
    for world, w in sorted(p['worlds'].items()):
        for i, r in enumerate(w['rows']):
            n=r['targetedAttempts']
            unit, rem=divmod(r['fullAllocationCents'],r['failedCohort'])
            assert rem==0 and n<=r['failedCohort']
            if not n: continue
            for rate in (0,2500,5000,7500,10000):
                for phase in (0,2500,5000,7500):
                    for lag in (1,2,3):
                        for deadline in (1,2,3,4,6):
                            fixed=run(n,rate,phase,lag,deadline,n)
                            staged=run(n,rate,phase,lag,deadline,1)
                            # Independent two-attempt timing oracle for this pinned 50% floor fixture.
                            assert n==2
                            a=int(deadline>=lag); b=int(deadline>=lag+1)
                            x=(rate+phase)//10000; y=(2*rate+phase)//10000-x
                            assert fixed==(a+b,a*x+b*y)
                            c=int(deadline>=2*lag and not x)
                            assert staged==(a+c,a*x+c*y)
                            assert staged[0]<=fixed[0] and staged[1]<=fixed[1]
                            rows.append(dict(world=world,program=r['program'],rate=rate,phase=phase,lag=lag,deadline=deadline,fixed=fixed,staged=staged,conservedCents=(fixed[0]-staged[0])*unit))
    return rows


def main(path):
    with open(path,'rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==ARCHIVE
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('release.json')); assert m['sourceCommitSha']==COMMIT
        name='workbench/'+m['workbench']['id']+'/cityos/public-context.js'
        raw=z.read(name); assert hashlib.sha256(raw).hexdigest()==m['files'][name]
        def find(v):
            if isinstance(v,dict):
                if v.get('schemaVersion')=='public-service-recovery-v1': yield v
                else:
                    for x in v.values(): yield from find(x)
            elif isinstance(v,list):
                for x in v: yield from find(x)
        p=list(find(json.loads(raw.decode().removeprefix('export default ').strip().removesuffix(';')))); assert len(p)==1
        rows=evaluate(p[0])
    print(json.dumps(rows,sort_keys=True,separators=(',',':')))

if __name__=='__main__': main(sys.argv[1])
