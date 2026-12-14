import gzip,struct,collections
from pathlib import Path
import csv
root=Path(__file__).resolve().parent
b=gzip.decompress((root/'data/repodb.RData').read_bytes()); p=19; refs=[]
def i():
 global p
 x=struct.unpack_from('>i',b,p)[0];p+=4;return x
def obj():
 global p
 f=i();t=f&255
 if t==255:return refs[(f>>8)-1]
 if t in (254,0):return None
 if t==1:
  x=obj();refs.append(x);return x
 if t==9:
  n=i();x=None if n<0 else b[p:p+n].decode('utf8',errors='replace');p+=max(n,0);return x
 if t in (2,6):
  a=obj() if f&512 else None;tag=obj() if f&1024 else None;return (tag,obj(),obj())
 if t in (16,19):
  n=i(); x=[obj() for _ in range(n)]
 elif t in (10,13):
  n=i();x=list(struct.unpack_from('>'+str(n)+'i',b,p));p+=4*n
 elif t==14:
  n=i();x=list(struct.unpack_from('>'+str(n)+'d',b,p));p+=8*n
 else:raise Exception((p,f,t))
 a=obj() if f&512 else None
 return (x,a) if a else x
x=obj()
assert p==len(b) and x[0]=='drug.fr'
v,a=x[1]; names=a[1]
assert len(names)==len(v) and len(set(map(len,v)))==1
cols=['drug_name','drug_id','ind_name','ind_id','status','phase','DetailedStatus']
with (root/'data/repodb.csv').open('w',newline='',encoding='utf-8') as out:
 w=csv.writer(out);w.writerow(cols);w.writerows(zip(*(v[names.index(c)] for c in cols)))
print('Rows:',len(v[0]),'Status:',collections.Counter(v[names.index('status')]))
