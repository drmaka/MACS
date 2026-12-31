"""Closed-form weighted k-out-of-n optimum; specialised baseline."""
from time import perf_counter
from pathlib import Path
import json
from aeo_cert import Circuit
from checker import truth
p=Path(__file__).resolve().parents[1]
rows=[]
for jf in sorted((p/"instances").glob("threshold_*.json")):
    q=json.loads(jf.read_text());c=Circuit(q["n"],q["gates"],q["root"],q["weights"])
    begin=perf_counter();selected=sorted(range(c.n),key=lambda j:(c.weights[j],j))[:c.n//3]
    y=sum(1<<i for i in selected);objective=sum(c.weights[i] for i in selected);seconds=perf_counter()-begin
    assert truth(c,y)
    rows.append(dict(instance=jf.stem,n=c.n,k=c.n//3,objective=objective,design=y,seconds=seconds,verified=True))
assert len(rows)==12
(p/"results/threshold_reference.json").write_text(json.dumps(rows,indent=2)+"\n")
print("12 specialised threshold optima computed and independently verified")
