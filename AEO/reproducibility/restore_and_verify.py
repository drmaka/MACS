"""Verify immutable release files, reconstruct source/data, and reconcile run archives."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, tarfile, zipfile, csv, collections
def digest(b):return hashlib.sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--dest',type=Path,required=True);a=p.parse_args()
a.dest.mkdir(parents=True,exist_ok=True)
for line in (ROOT/'SHA256SUMS').read_text().splitlines():
 h,n=line.split('  ',1);assert digest((ROOT/n).read_bytes())==h,n
manifest=json.loads((ROOT/'payload_manifest.json').read_text())
expected={r['path']:r for r in manifest['files']};seen=set()
for file in sorted((ROOT/'archives').glob('*.zip')):
 with zipfile.ZipFile(file) as z:
  assert z.testzip() is None
  for n in z.namelist():
   pp=PurePosixPath(n);assert not pp.is_absolute() and '..' not in pp.parts and n not in seen
   b=z.read(n);r=expected[n];assert len(b)==r['size'] and digest(b)==r['sha256'],n
   out=a.dest/n;out.parent.mkdir(parents=True,exist_ok=True)
   if out.exists():assert out.read_bytes()==b,n
   else:out.write_bytes(b)
   seen.add(n)
assert seen==set(expected)
print('Verified/reconstructed',len(seen),'scientific payload files.')
r=a.dest/'aeo/revision';counts={}
for stage,target in [('GATE_06',1864),('GATE_07',224),('GATE_08',72)]:
 outcomes={};files=0;shards=0
 for idx in (r/stage/'results').rglob('*.tar.gz.index.json'):
  doc=json.loads(idx.read_text());archive=Path(str(idx).removesuffix('.index.json'))
  if 'sha256' in doc:assert digest(archive.read_bytes())==doc['sha256']
  index={x['path']:x for x in doc['files']};shards+=1
  with tarfile.open(archive,'r:gz') as tar:
   members=tar.getmembers();assert {m.name for m in members}==set(index) and len(members)==len(index)
   for m in members:
    assert m.isfile();b=tar.extractfile(m).read();it=index[m.name]
    assert digest(b)==it['sha256'] and len(b)==it['bytes'];files+=1
    if m.name.endswith('/receipt.json'):
     q=json.loads(b);seq=q['seq'];assert seq not in outcomes;outcomes[seq]=q
 assert set(outcomes)==set(range(1,target+1)),(stage,len(outcomes),target)
 counted=dict(collections.Counter(q['status'] for q in outcomes.values()))
 counts[stage]=counted;print(stage,shards,'archives;',files,'raw files;',target,'receipts;',counted)
assert counts=={'GATE_06':{'optimal':1081,'timeout':763,'infeasible':20},'GATE_07':{'optimal':209,'timeout':15},'GATE_08':{'optimal':52,'timeout':10,'infeasible':10}},counts
assert len((r/'GATE_06/results/exact_n16_all.jsonl').read_text().splitlines())==56
for stage,f,n in [('GATE_07','ablation_metrics.csv',224),('GATE_08','application_metrics.csv',72)]:
 with (r/stage/'results'/f).open() as inp:assert len(list(csv.DictReader(inp)))==n
with (a.dest/'aeo/certified_search/results/raw.csv').open() as inp:assert len(list(csv.DictReader(inp)))==300
print('PASS: all baseline and revised experimental counts; 56 exact references.')
