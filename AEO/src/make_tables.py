import json,csv
from pathlib import Path
p=Path(__file__).resolve().parents[1]
r=json.loads((p/"results/summary.json").read_text())
a=list(csv.DictReader((p/"results/raw.csv").open()))
methods=["downset","grow","single","batch","direct"]
families=[("cover","Covering"),("vertex","Vertex cover"),("complement","Complementary"),("causal","Causal tree"),("threshold","Threshold"),("all","Total")]
lookup={(x["family"],x["method"]):x for x in r["families"]}
s=[r"\begin{table}[htbp]\centering",r"\caption{Instances solved to reported optimality by family (12 instances per family).}",r"\label{tab:families}",r"\begin{tabular}{lrrrrr}\toprule",r"Family & Downset & Grow & Single & Batch & Direct\\\midrule"]
for f,name in families:
    if f=="all":s.append(r"\midrule")
    s.append(name+" & "+" & ".join(str(lookup[f,m]["solved"]) for m in methods)+r"\\")
s+=[r"\bottomrule\end{tabular}\end{table}",r"\begin{table}[htbp]\centering",r"\caption{Instances solved by catalogue size (15 instances per size).}",r"\label{tab:sizes}",r"\begin{tabular}{rrrrrr}\toprule",r"$n$ & Downset & Grow & Single & Batch & Direct\\\midrule"]
for n in [8,16,24,48]:s.append(str(n)+" & "+" & ".join(str(sum(x["status"]=="optimal" for x in a if int(x["n"])==n and x["method"]==m)) for m in methods)+r"\\")
s += [r"\bottomrule\end{tabular}\end{table}",r"\begin{table}[htbp]\centering",r"\caption{Paired comparisons with AEO-Cert Batch on commonly solved instances. Ratios greater than one favour batching. Dashes indicate that oracle counts are not comparable.}",r"\label{tab:paired}",r"\begin{tabular}{lrrrr}\toprule",r"Comparator & Common & Batch faster & Call ratio & Time ratio\\\midrule"]
for m in ["downset","grow","single","direct"]:
    x=r["paired"][m]
    cr="--" if x["median_oracle_ratio"] is None else f'{x["median_oracle_ratio"]:.2f}'
    s.append(f'{m.capitalize()} & {x["common"]} & {x["batch_faster"]} & {cr} & {x["median_speed_ratio"]:.2f}'+r"\\")
s+=[r"\bottomrule\end{tabular}\end{table}"]
import subprocess, sys, io
raw = subprocess.check_output([sys.executable, str(p/"src/family_performance.py"), str(p/"results/raw.csv")], text=True)
(p/"results/family_performance.csv").write_text(raw)
fb = {x["family"]:x for x in csv.DictReader(io.StringIO(raw)) if x["comparator"]=="direct"}
s += [r"\begin{table}[htbp]\centering",r"\caption{Paired direct-MILP comparison by benchmark family. Each family contains 12 instances. The ratio is the median of direct elapsed time divided by batch elapsed time on the common solved subset.}",r"\label{tab:familypaired}",r"\begin{tabular}{lrrrrr}\toprule",r"Family & Batch & Direct & Common & Batch faster & Ratio\\\midrule"]
for f,name in families[:-1]:
    x=fb[f]
    s.append(f'{name} & {x["batch_solved"]} & {x["comparator_solved"]} & {x["common_solved"]} & {x["batch_faster"]} & {float(x["median_paired_time_ratio"]):.2f}'+r"\\")
s += [r"\bottomrule\end{tabular}\end{table}"]
(p/"results/tables_results.tex").write_text("\n".join(s)+"\n")
