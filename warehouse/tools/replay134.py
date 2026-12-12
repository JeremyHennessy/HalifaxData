"""Build a new copy only. Applies the V11 statistical import to the exact reconciled V10 private parent."""
import sqlite3,sys,hashlib
from pathlib import Path
import stats11v12 as stats11
PRIVATE='6791d2124654373c746dbd7a185810c5b736cc08e3a8f80b928bd1be363135d5'
def verify(c):
 assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
 names=[r[0] for r in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
 return len(names),sum(len(c.execute('pragma table_info("'+n+'")').fetchall()) for n in names)
if __name__=='__main__':
 src,dest,site=map(Path,sys.argv[1:])
 assert stats11.sha(src)==PRIVATE and not dest.exists()
 assert stats11.sha(site)=='a48e7567d305de76a98cdc1f11cd7280abff2091c2046bacf3be19325e140295'
 assert verify(sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True))==(134,1234)
 stats11.build(src,dest,PRIVATE)
 c=sqlite3.connect(dest.resolve().as_uri()+'?mode=ro',uri=True)
 assert verify(c)==(142,1298)
 c.execute('attach database ? as site',(site.resolve().as_uri()+'?mode=ro',))
 for t in ('cube_product','cube_dimension','cube_member','cube_field','cube_vector','cube_link','halifax_cpi','cpi_comparison'):
  for a,b in (('main','site'),('site','main')):
   assert not c.execute('select * from '+a+'.'+t+' except select * from '+b+'.'+t+' limit 1').fetchone()
 print(stats11.sha(dest))
