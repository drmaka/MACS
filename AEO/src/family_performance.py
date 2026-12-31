import csv, json, statistics, sys
from pathlib import Path
rows=list(csv.DictReader(open(sys.argv[1],newline='')))
methods=['downset','grow','single','batch','direct']
families=['cover','vertex','complement','causal','threshold']
assert len(rows)==300
index={(r['family'],r['n'],r['seed'],r['method']): r for r in rows}
assert len(index)==len(rows)
out=[]
for fam in families:
    rs=[r for r in rows if r['family']==fam]
    assert len(rs)==60
    for m in methods:
        if m=='batch': continue
        pairs=[(r,index[(r['family'],r['n'],r['seed'],m)]) for r in rs
            if r['method']=='batch' and r['status']=='optimal' and index[(r['family'],r['n'],r['seed'],m)]['status']=='optimal']
        out.append(dict(family=fam, comparator=m,
            batch_solved=sum(r['method']=='batch' and r['status']=='optimal' for r in rs),
            comparator_solved=sum(r['method']==m and r['status']=='optimal' for r in rs),
            common_solved=len(pairs),
            batch_faster=sum(float(a['seconds'])<float(b['seconds']) for a,b in pairs),
            median_paired_time_ratio=statistics.median(float(b['seconds'])/float(a['seconds']) for a,b in pairs) if pairs else None,
            median_paired_call_ratio=statistics.median(float(b['calls'])/float(a['calls']) for a,b in pairs) if pairs and m!='direct' else None))
writer=csv.DictWriter(sys.stdout,fieldnames=list(out[0].keys()),lineterminator='\n')
writer.writeheader(); writer.writerows(out)
