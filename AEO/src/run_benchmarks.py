import csv,json,platform,sys,os,scipy,numpy
from pathlib import Path
from benchmarks import generate
from aeo_cert import search,direct
from checker import exhaustive,truth
BASE=Path(__file__).resolve().parents[1]
methods=["downset","grow","single","batch","direct"]
fields=["family","n","seed","gates","method","reference","status","design","objective","lower_bound","verified","calls","cut_checks","master_calls","cuts","generated_cuts","seconds"]
def run():
    out=BASE/"results"; ins=BASE/"instances"; out.mkdir(exist_ok=True);ins.mkdir(exist_ok=True)
    env=dict(python=sys.version,platform=platform.platform(),scipy=scipy.__version__,numpy=numpy.__version__,cpu=platform.processor(),threads=os.environ.get("OMP_NUM_THREADS"),limit_seconds=2,max_calls=200,K=8)
    (out/"environment.json").write_text(json.dumps(env,indent=2)+"\n")
    with (out/"raw.csv").open("w",newline="") as f,(out/"certificates.jsonl").open("w") as ledger:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        ix=0
        for family in ["cover","vertex","complement","causal","threshold"]:
            for n in (8,16,24,48):
                for seed in (202601,202602,202603):
                    c=generate(family,n,seed)
                    ident=f"{family}_{n}_{seed}"
                    (ins/(ident+".json")).write_text(json.dumps(dict(n=n,gates=c.gates,root=c.root,weights=c.weights,seed=seed,family=family),separators=(",",":"))+"\n")
                    ref=exhaustive(c) if n==8 else None
                    batch=[]
                    for method in methods[ix%5:]+methods[:ix%5]:
                        r=direct(c,2) if method=="direct" else search(c,method,2,200)
                        records=r.pop("cut_ledger")
                        if r["design"] is not None: assert truth(c,r["design"])
                        if r["status"]=="optimal" and ref is not None: assert r["objective"]==ref[0],(ident,method,r,ref)
                        row=dict(family=family,n=n,seed=seed,gates=len(c.gates),method=method,reference=ref[0] if ref else None,verified=r["design"] is not None,**r)
                        writer.writerow(row);f.flush()
                        ledger.write(json.dumps(dict(instance=ident,method=method,ledger=records,design=r["design"],status=r["status"]))+"\n");ledger.flush()
                        batch.append(row)
                    opt={r["objective"] for r in batch if r["status"]=="optimal"}
                    assert len(opt)<=1,(ident,opt)
                    print(ident, " ".join(f'{r["method"]}:{r["status"]}:{r["objective"]}:{r["calls"]}' for r in batch),flush=True)
                    ix+=1
        print(f"{ix} instances, {ix*len(methods)} runs completed",flush=True)
if __name__=="__main__":run()
