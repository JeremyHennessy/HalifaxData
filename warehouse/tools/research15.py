"""Run after replay146.py only on a verified, distinct research successor."""
from replay146 import check,site_digest
from capacity15 import *
if __name__=='__main__':
 src,dest,old,new=map(Path,sys.argv[1:])
 assert sha(old)==site_digest and sha(new)=='0f892a8585d4b11db56b8f42e22ea3afde7997598308ecbe524fe5cc81f9faf7'
 assert verify(ro(src))==(159,1466) and not dest.exists()
 check(src,old,NAMES)
 build15(src,dest,sha(src))
 assert verify(ro(dest))==(164,1511)
 check(dest,new,names15)
 print(sha(dest))
