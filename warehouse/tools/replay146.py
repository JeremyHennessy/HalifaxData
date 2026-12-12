"""Extend a copy of the exact private 146-table warehouse and compare the shared tables with the verified Site copy. Do not publish private records."""
import sys,sqlite3,hashlib
from pathlib import Path
import occupation13 as occ,treasury14 as fiscal
from replay134 import verify
DB='3849566cc8151a770a7b108eba8d0782a2cf52c98d2d848980ba3ec88a70ae05'
site_digest='4a21bbf48d9e4da6f3c182a17e463c3f517c23d7047d8bac211a664cea880716'
def check(db,site,tables):
 c=occ.ro(db);c.execute('attach database ? as v',(site.resolve().as_uri()+'?mode=ro',))
 for table in tables:
  assert table.isidentifier()
  assert list(c.execute('pragma main.table_info('+table+')'))==list(c.execute('pragma v.table_info('+table+')')),table
  assert c.execute(f'select count(*) from main.{table}').fetchone()==c.execute(f'select count(*) from v.{table}').fetchone()
  for left,right in [('main','v'),('v','main')]:
   assert c.execute(f'select * from {left}.{table} except select * from {right}.{table} limit 1').fetchone()==None,table
 c.close()
if __name__=='__main__':
 parent,mid,dest,site=map(Path,sys.argv[1:])
 assert occ.sha(parent)==DB and verify(occ.ro(parent))==(146,1337)
 assert occ.sha(site)==site_digest and not mid.exists() and not dest.exists() and mid!=dest
 occ.build(parent,mid,DB)
 assert verify(occ.ro(mid))==(151,1387)
 check(mid,site,occ.append+occ.new)
 fiscal.build(mid,dest,occ.sha(mid))
 assert verify(occ.ro(dest))==(159,1466)
 check(dest,site,occ.append+occ.new+fiscal.NAMES)
 assert occ.sha(parent)==DB
 print('Outputs for independent validation',occ.sha(mid),occ.sha(dest))
