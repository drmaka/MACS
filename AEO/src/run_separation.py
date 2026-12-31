"""Analytical separation fixture: equal-weight mandatory inputs."""
from aeo_cert import Circuit,search,direct
import json,math
from pathlib import Path
out=[]
for n in (4,6,8,16,32):
    c=Circuit(n,[("var",i) for i in range(n)]+[("and",list(range(n)))],n,[1]*n)
    for k in (1,2,4,8):
        r=search(c,"batch",limit=10,max_calls=10000,k=k)
        assert r["status"]=="optimal" and r["objective"]==n
        assert r["calls"]==math.ceil(n/k)+1
        r.pop("cut_ledger")
        out.append(dict(n=n,K=k,method="batch",expected_calls=math.ceil(n/k)+1,**r))
    if n<=6:
        r=search(c,"downset",limit=20,max_calls=10000)
        assert r["status"]=="optimal" and r["calls"]==2**n
        r.pop("cut_ledger");out.append(dict(n=n,K=None,method="downset",expected_calls=2**n,**r))
    r=direct(c,10);assert r["status"]=="optimal" and r["objective"]==n
    r.pop("cut_ledger");out.append(dict(n=n,K=None,method="direct",expected_calls=0,**r))
p=Path(__file__).resolve().parents[1]/"results"/"separation.json"
p.write_text(json.dumps(out,indent=2)+"\n")
print(f"{len(out)} analytical fixtures agree with expected objective and call counts")
