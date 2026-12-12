"""Offline comparison of exact recovered parent replay against published v6 research DB.
Run after ingest.py and verify.py, using only the authenticated local archives.
"""
import hashlib, json, sqlite3, sys
from pathlib import Path
from decimal import Decimal

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def q(s): return '"'+s.replace('"','""')+'"'
def ro(p): return Path(p).resolve().as_uri()+'?mode=ro'
def schema(c,s,t): return list(c.execute(f'pragma {s}.table_info({q(t)})'))
def table_set(c,s): return {r[0] for r in c.execute(f"select name from {s}.sqlite_master where type='table'")}

def reconcile(original, candidate, reconstructed, dictionary, out):
    assert sha(original)=='7a623d852ae332434363176b83735e6478283f0f07860d77e4153b640fd9e93e'
    assert sha(reconstructed)=='321f7e2f45248611f6e4bcc32d0a8d0593746f08dea185fc9cc6fd6ce1d876d9'
    out=Path(out);out.mkdir(exist_ok=False)
    c=sqlite3.connect(ro(candidate),uri=True);c.execute('attach database ? as original',(ro(original),));c.execute('attach database ? as reconstructed',(ro(reconstructed),))
    for s in ('main','original','reconstructed'):
        assert c.execute(f'pragma {s}.integrity_check').fetchall()==[('ok',)] and not c.execute(f'pragma {s}.foreign_key_check').fetchall()
    ts=table_set(c,'main');prior=table_set(c,'original');assert len(ts)==50 and len(prior)==45 and ts==table_set(c,'reconstructed')
    def equal(t,s,b,cols='*',other=None):
        a=f'select {cols} from {s}.{q(t)}';z=f'select {other or cols} from {b}.{q(t)}'
        assert c.execute(f'select count(*) from ({a})').fetchone()==c.execute(f'select count(*) from ({z})').fetchone()
        return not any(c.execute(f'{x} except {y} limit 1').fetchone() for x,y in [(a,z),(z,a)])
    def sql(s,t):return c.execute(f'select sql from {s}.sqlite_master where type=\'table\' and name=?',(t,)).fetchone()[0]
    def contract(s,t):
        return (schema(c,s,t),sql(s,t),list(c.execute(f'pragma {s}.foreign_key_list({q(t)})')),list(c.execute(f'pragma {s}.index_list({q(t)})')))
    for t in prior: assert contract('main',t)==contract('original',t) and equal(t,'main','original'),t
    rename={'statcan_metadata_notes':{'note':'publisher_note'},'statcan_dimension_members':{'parent_id':'parent_member_id','member_notes':'note_ids','member_definitions':'definition'}}
    changed={'care_operating_reconciliation',*rename};same=ts-changed
    for t in same: assert contract('main',t)==contract('reconstructed',t) and equal(t,'main','reconstructed'),t
    for t,m in rename.items():
        cols=[r[1] for r in schema(c,'reconstructed',t)]
        assert equal(t,'main','reconstructed',','.join(q(m.get(x,x)) for x in cols),','.join(map(q,cols))),t
    t='care_operating_reconciliation';cols=[r[1] for r in schema(c,'main',t)];qcols=','.join(map(q,cols)); rows=[list(c.execute(f'select {qcols} from {s}.{t} order by digest,year')) for s in ['main','reconstructed']];assert len(rows[0])==len(rows[1])==21
    diffs=[]
    for a,b in zip(*rows):
        for k,x,y in zip(cols,a,b):
            if x==y:continue
            assert k=='rounding_bound' and abs(Decimal(x)-Decimal(y))<Decimal('1e-26')
            diffs.append(dict(digest=a[0],year=a[1],field=k,original=x,reconstructed=y,absolute_delta=str(abs(Decimal(x)-Decimal(y)))))
        for row in (a,b):assert Decimal(row[cols.index('absolute_residual')])<=Decimal(row[cols.index('rounding_bound')])
    assert len(diffs)==11
    d=json.loads(Path(dictionary).read_text());fields=d['columns'];seen=set()
    for x in fields:
        t=x['table'];x['name']=rename.get(t,{}).get(x['name'],x['name']);key=(t,x['name']);assert key not in seen;seen.add(key)
        p=next(r for r in schema(c,'main',t) if r[1]==x['name']);x['notNullDeclared']=bool(p[3]);x['primaryKeyOrder']=p[5];x['sqliteType']=p[2];x['defaultValue']=p[4]
    assert seen=={(t,r[1]) for t in ts for r in schema(c,'main',t)} and len(seen)==538
    # Original constraints are restored, not merely renamed in the UI.
    receipt=dict(originalParentSHA256=sha(original),reconstructedV6SHA256=sha(reconstructed),candidateSHA256=sha(candidate),priorTablesIdentical=45,unchangedReconstructionTables=47,renamedMetadataTables=2,careRows=21,roundingBoundDifferences=diffs,fields=len(seen),tables=len(ts),integrity='ok',foreignKeyErrors=0,sourceRequests=0,sqliteVersion=sqlite3.sqlite_version,scope='Exact original parent replay. All original schemas and records preserved. Reconstruction differed in three schemas; 11 rounding bounds only after named alignment. No change in reported care values or pass/fail outcomes. Candidate not deployed.')
    d['receipt'].update(originalPrivate45HashMatched=True,sha256=sha(candidate),scope=receipt['scope'],originalParentSHA256=sha(original),reconstructedV6SHA256=sha(reconstructed))
    (out/'reconciliation.json').write_text(json.dumps(receipt,indent=2)+'\n');(out/'dictionary.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k!='roundingBoundDifferences'},indent=2))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    reconcile(*sys.argv[1:])
