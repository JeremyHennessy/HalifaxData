"""Merge independently verified capital tables into the verified workforce successor of the same research checkpoint."""
from investment import *
from subprocess import run
if not __debug__:raise RuntimeError('Assertions required')
parent,workforce,capital,dest=map(Path,sys.argv[1:])
assert not dest.exists() and sha(parent) in ('321f7e2f45248611f6e4bcc32d0a8d0593746f08dea185fc9cc6fd6ce1d876d9',master)
for script,db in [('verify_work.py',workforce),('verify_investment.py',capital)]:
 run([sys.executable,script,str(db)],check=True)
shutil.copyfile(workforce,dest)
c=sqlite3.connect(dest,uri=True);c.execute('pragma foreign_keys=on')
for name,p in [('parent',parent),('w',workforce),('cap',capital)]:
 c.execute('attach database ? as '+name,(p.resolve().as_uri()+'?mode=ro',))
def tables(db):return dict(c.execute(f"select name,sql from {db}.sqlite_master where type='table' and name not like 'sqlite_%'"))
def unchanged(a,b):
 for t,sql in tables(a).items():
  assert sql==tables(b)[t]
  assert c.execute(f'select count(*) from {a}."{t}"').fetchone()==c.execute(f'select count(*) from {b}."{t}"').fetchone()
  for l,r in [(a,b),(b,a)]:
   assert not c.execute(f'select * from {l}."{t}" except select * from {r}."{t}" limit 1').fetchone(),t
assert set(tables('w'))==set(tables('parent'))|{'work_'+n for n in ('release','series','cell','note','mapping','employment_link')}
unchanged('parent','w')
unchanged('parent','cap')
c.execute('begin')
for n in ('release','series','cell','note','mapping','balance'):
 t='investment_'+n
 c.execute(tables('cap')[t]);c.execute(f'insert into main.{t} select * from cap.{t}')
unchanged('w','main');unchanged('cap','main')
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
print(len(tables('main')))
c.commit();c.close();print(sha(dest))
