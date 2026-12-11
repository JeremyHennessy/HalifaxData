"""Offline cumulative merger: no external requests, no production writes."""
import csv, hashlib, io, json, pathlib, shutil, sqlite3, sys, zipfile
from decimal import Decimal
from collections import Counter
BASE='4725485fc4eb7e7f38b7137c2c36f8a0df906289e698ce80cb42803737a9e022'
OVERLAY='f639604359e6ee56dbab92fe8375afbd5863911e1d08cee9942a639c4aae64fa'
NEW=('statcan_metadata_notes','statcan_dimension_members','care_operating_reconciliation')
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def tables(c,s):return [r[0] for r in c.execute(f"select name from {s}.sqlite_master where type='table' order by name")]
def same(c,t,left,right):
    assert c.execute(f'select count(*) from {left}."{t}"').fetchone()==c.execute(f'select count(*) from {right}."{t}"').fetchone(),t
    for a,b in [(left,right),(right,left)]:
        assert not c.execute(f'select * from {a}."{t}" except select * from {b}."{t}" limit 1').fetchone(),t

def run(src,overlay,out):
    base=src/'research-warehouse.sqlite'; old=overlay/'successor.sqlite'
    assert sha(base)==BASE and sha(old)==OVERLAY
    shutil.copyfile(base,out)
    c=sqlite3.connect(out);c.row_factory=sqlite3.Row;c.execute('pragma foreign_keys=on')
    c.execute('attach database ? as prior',(str(base),));c.execute('attach database ? as overlay',(str(old),))
    prior=tables(c,'prior');assert len(prior)==39 and not set(NEW)&set(prior)
    for t in NEW:
        c.execute(c.execute('select sql from overlay.sqlite_master where name=?',(t,)).fetchone()[0])
    # Check the entire retained original population, with exact source locator and header mapping.
    per=[]
    for v in c.execute('select * from statcan_vintages order by product').fetchall():
        d,p=v['digest'],v['product']; zpath=src/(p+'.zip');assert sha(zpath)==d and zpath.stat().st_size==v['bytes']
        health=p in ('13100837','13100933'); geo='Nova Scotia, place of residence' if p=='13100933' else 'Nova Scotia'
        query='select o.*,s.* from health_observations o join health_series s using(series_id) where s.digest=?' if health else 'select n.*,s.industry,s.gender,s.prices from statcan_ns_cells n join statcan_series s using(digest,vector) where n.digest=?'
        stored={r['csv_record']:dict(r) for r in c.execute(query,(d,))}
        mapping=dict(c.execute('select publisher_field,target_field from statcan_csv_fields where digest=?',(d,)).fetchall())
        counts=Counter(); series=Counter()
        with zipfile.ZipFile(zpath) as z:
            with z.open(p+'.csv') as f:
                reader=csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''))
                assert set(reader.fieldnames)==set(mapping),(p,'header')
                assert len(set(mapping.values()))==len(mapping)
                for i,row in enumerate(reader,1):
                    counts['all']+=1
                    if row['GEO']!=geo:continue
                    m={mapping[k]:val for k,val in row.items()};s=stored.pop(i)
                    for k,val in m.items():
                        expected=int(val) if k in ('year','decimals') else val
                        assert s[k]==expected,(p,i,k,s[k],expected)
                    val=m['token']; numeric=s['value_decimal']
                    assert (numeric is None if val=='' else numeric is not None and Decimal(numeric)==Decimal(val)),(p,i,'numeric')
                    counts['ns']+=1; counts['unavailable']+=numeric is None;series[m['vector']]+=1
                assert counts['all']==v['source_rows'] and counts['ns']==v['ns_rows'] and not stored,(p,counts,v['ns_rows'])
            section=None; notes=members=0
            for row in csv.reader(io.StringIO(z.read(p+'_MetaData.csv').decode('utf-8-sig'))):
                if not row or not any(row):section=None;continue
                if row[:2]==['Note ID','Note']:section='note';continue
                if row[:2]==['Dimension ID','Member Name']:section='member';continue
                if section=='note' and len(row)==2 and row[0].isdigit():
                    c.execute('insert into statcan_metadata_notes values(?,?,?)',(d,int(row[0]),row[1]));notes+=1
                elif section=='member' and len(row)==8 and row[0].isdigit():
                    c.execute('insert into statcan_dimension_members values(?,?,?,?,?,?,?,?,?)',(d,row[0],row[3],row[1],row[2],row[4],row[5],row[6],row[7]));members+=1
        per.append({'product':p,'sha256':d,'source_rows':counts['all'],'ns_cells':counts['ns'],'unavailable':counts['unavailable'],'series':len(series),'headers':len(mapping),'notes':notes,'members':members})
    # Confirm exact earlier metadata was reproduced, not overwritten or dropped.
    for t in NEW[:2]:
        assert not c.execute(f'select * from overlay.{t} except select * from main.{t} limit 1').fetchone(),t
    # Verify each retained care reconciliation still points to identical source cells and arithmetic.
    for r in c.execute('select * from overlay.care_operating_reconciliation order by digest,year').fetchall():
        for prefix,valname in [('revenue','revenue_millions'),('expense','expense_millions'),('wage','wages_millions'),('result','reported_result')]:
            cell=c.execute('select value_decimal,unit,scale from statcan_ns_cells where digest=? and year=? and vector=?',(r['digest'],r['year'],r[prefix+'_vector'])).fetchone()
            assert cell and Decimal(cell[0])==Decimal(r[valname])
            assert cell[1]+' '+cell[2]==(r['result_unit'] if prefix=='result' else 'Dollars millions')
        rev,exp,wage=map(Decimal,(r['revenue_millions'],r['expense_millions'],r['wages_millions']))
        result=rev-exp if r['control_scope']=='public control' else (rev-exp)*100/rev
        assert result==Decimal(r['computed_result']) and wage/exp*100==Decimal(r['wage_share_percent'])
        assert abs(result-Decimal(r['reported_result']))==Decimal(r['absolute_residual'])<=Decimal(r['rounding_bound'])
        c.execute('insert into care_operating_reconciliation values('+','.join('?' for _ in r)+')',tuple(r))
    same(c,NEW[2],'main','overlay')
    for t in prior:same(c,t,'main','prior')
    assert [tuple(r) for r in c.execute('pragma integrity_check')]==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
    counts={t:c.execute(f'select count(*) from {t}').fetchone()[0] for t in NEW}
    cols=sum(len(c.execute(f'pragma table_info("{t}")').fetchall()) for t in tables(c,'main'))
    receipt={'base_sha256':BASE,'overlay_sha256':OVERLAY,'prior_tables_preserved':len(prior),'tables':len(tables(c,'main')),'physical_fields':cols,'new_table_counts':counts,'products':per,'ns_cells_checked':sum(x['ns_cells'] for x in per),'unavailable':sum(x['unavailable'] for x in per),'source_headers':sum(x['headers'] for x in per),'source_rows_scanned':sum(x['source_rows'] for x in per),'source_requests':0,'scope':'Original retained CSV and metadata exact readback; no new acquisition, audited account admission or native import.'}
    c.commit();c.close();receipt['database_sha256']=sha(out);return receipt
if __name__=='__main__':print(json.dumps(run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3])),indent=2))
