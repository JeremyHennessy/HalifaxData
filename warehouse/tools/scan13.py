from vacancy10 import *
z=zipfile.ZipFile('occupation.zip')
for p in ['14100408','14100409','14100412','14100416','14100417']:
 r=json.loads(z.read(p+'.json'));print(p,r.get('status'),r.get('bytes'),r.get('error'),flush=True)
 if not r.get('sha256'):continue
 b=z.read(p+'.zip');assert hashlib.sha256(b).hexdigest()==r['sha256'] and len(b)==r['bytes']
 f=zipfile.ZipFile(io.BytesIO(b))
 m=f.read(p+'_MetaData.csv').decode('utf-8-sig');Path(p+'meta.txt').write_text(m)
 csvrows=csv.reader(io.TextIOWrapper(f.open(p+'.csv'),encoding='utf-8-sig',newline=''))
 head=next(csvrows);print(head,flush=True)
 counter=collections.Counter();v=set();dims=collections.defaultdict(set);dates=set()
 with open(p+'ns.csv','w') as out:
  w=csv.writer(out);w.writerow(['csv_record']+head)
  for i,row in enumerate(csvrows,1):
   if row[1]!='Nova Scotia':continue
   assert len(row)==len(head)
   if not v:print(row,flush=True)
   w.writerow([i]+row);v.add(row[-7]);dates.add(row[0]);counter[row[-4],bool(row[-5])]+=1
   for j,t in enumerate(row[3:-7]):dims[j].add(t)
 print(p,i,len(v),min(dates),max(dates),sum(counter.values()),counter,flush=True)
 print([(x,len(s),sorted(s)[:2]) for x,s in dims.items()],flush=True)
