"""Independent archive audit, plus result tables generated from raw run records."""
import csv,json,statistics,sys,gzip
from pathlib import Path
from checker import truth,exhaustive
from aeo_cert import Circuit
p=Path(__file__).resolve().parents[1]
results=list(csv.DictReader((p/"results/raw.csv").open()))
ledgerfile=p/"results/certificates.jsonl"
ledger_text=ledgerfile.read_text() if ledgerfile.exists() else gzip.open(str(ledgerfile)+".gz","rt").read()
ledgers=[json.loads(s) for s in ledger_text.splitlines()]
assert len(results)==len(ledgers)==300
instances={}
for jf in sorted((p/"instances").glob("*.json")):
    q=json.loads(jf.read_text());instances[jf.stem]=Circuit(q["n"],q["gates"],q["root"],q["weights"])
assert len(instances)==60
keys=set();cut_count=0;opt_count=0;ref_count=0
by={}
for row,ledger in zip(results,ledgers):
    ident=f'{row["family"]}_{row["n"]}_{row["seed"]}'
    assert ident==ledger["instance"] and row["method"]==ledger["method"] and row["status"]==ledger["status"]
    assert (ident,row["method"]) not in keys;keys.add((ident,row["method"]))
    c=instances[ident]
    for y,b in ledger["ledger"]:
        assert y&b==0 and not b&~c.full and not truth(c,c.full^b)
        cut_count+=1
    assert int(row["generated_cuts"])==len(ledger["ledger"])
    if row["status"]=="optimal":
        y=int(row["design"]);assert y==ledger["design"] and truth(c,y)
        cost=sum(c.weights[j] for j in range(c.n) if y&(1<<j))
        assert cost==int(row["objective"])==int(float(row["lower_bound"]))
        by.setdefault(ident,set()).add(cost);opt_count+=1
        if c.n==8:
            assert cost==exhaustive(c)[0];ref_count+=1
assert all(len(v)==1 for v in by.values())
methods=["downset","grow","single","batch","direct"];families=["cover","vertex","complement","causal","threshold"]
summary=[]
for fam in families+["all"]:
    for m in methods:
        arr=[r for r in results if r["method"]==m and (fam=="all" or r["family"]==fam)]
        solved=[r for r in arr if r["status"]=="optimal"]
        summary.append(dict(family=fam,method=m,runs=len(arr),solved=len(solved),median_all_seconds=statistics.median(float(r["seconds"]) for r in arr),median_solved_calls=statistics.median(int(r["calls"]) for r in solved) if solved else None,median_solved_seconds=statistics.median(float(r["seconds"]) for r in solved) if solved else None))
pairs={}
for m in methods:
    if m=="batch":continue
    x={f'{r["family"]}_{r["n"]}_{r["seed"]}':r for r in results if r["method"]==m and r["status"]=="optimal"}
    a={f'{r["family"]}_{r["n"]}_{r["seed"]}':r for r in results if r["method"]=="batch" and r["status"]=="optimal"}
    common=sorted(x.keys()&a.keys())
    ratios=[float(x[i]["seconds"])/float(a[i]["seconds"]) for i in common]
    pairs[m]=dict(common=len(common),batch_faster=sum(v>1 for v in ratios),median_speed_ratio=statistics.median(ratios) if ratios else None,median_oracle_ratio=statistics.median(int(x[i]["calls"])/int(a[i]["calls"]) for i in common) if common and m!="direct" else None,batch_fewer_oracle_calls=sum(int(a[i]["calls"])<int(x[i]["calls"]) for i in common) if m!="direct" else None)
threshold={x["instance"]:x["objective"] for x in json.loads((p/"results/threshold_reference.json").read_text())}
threshold_parity=0
for row in results:
    if row["family"]=="threshold" and row["status"]=="optimal":
        ident=f'{row["family"]}_{row["n"]}_{row["seed"]}'
        assert int(row["objective"])==threshold[ident]
        threshold_parity+=1
report=dict(threshold_parity=threshold_parity,instances=len(instances),runs=len(results),verified_cuts=cut_count,verified_optimal_witnesses=opt_count,reference_comparisons=ref_count,agreement_instances=len(by),families=summary,paired=pairs)
(p/"results/summary.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
