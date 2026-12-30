"""New independent experiments. Existing baseline artifacts read, not rerun."""
import copy,csv,hashlib,json,random,sys,time
from pathlib import Path
from fractions import Fraction as F
R=Path(__file__).resolve().parents[1];OUT=R/'results';OUT.mkdir(exist_ok=True)
BASE=R.parent/'reference_enumerator'
if not BASE.is_dir():BASE=R.parent/'acvm_research'
sys.path.insert(0,str(R/'src'));sys.path.insert(0,str(BASE/'src'))
from graph_solver import Graph
from witness import verify
from schema import catalogue
from fixtures import separate,clairvoyance,one_path,long_case
from acvm import macs as ref_macs
M=json.loads((BASE/'data'/'benchmark.json').read_text());rho=F(1);eps=F(1,8)
def dump(name,obj):(OUT/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def table(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def zstr(z):return ''.join(str(i) for i in z)
def verified(m,r,rho=F(1),eps=F(1,8),strict=False):
    if r['status']=='FEASIBLE':
        check=verify(m,r,rho,eps,strict);assert check['verified'],check
        return True
    return False
def optimum(m,rho=F(1),eps=F(1,8),strict=False):
    o=Graph(m,rho,eps,strict).optimize()
    if 'best' in o:verified(m,o['best'],rho,eps,strict)
    return o
def pick(m,r):
    return r.get('best',{})
def fullcheck(m,r):
    if not r:return 'NOT_APPLICABLE'
    return Graph(m).solve(r['manifest'])['status']
def compact(r):
    if 'best' in r:
        b=r['best'];return {'status':r['status'],'manifest':zstr(b['manifest']),'mass':b['mass'],'cost':b['cost'],'reserve':b['reserve'],'mass_optima':r['mass_optima']}
    return {'status':r['status'],'manifest':'','mass':'','cost':'','reserve':'','mass_optima':''}
# 58 saved cases compared to genuinely independent MILPs.
saved={r['z']:r for r in csv.DictReader((BASE/'results'/'portfolios.csv').open())}
g=Graph(M);rows=[];feasible=[]
for z in catalogue(M):
    start=time.perf_counter();r=g.solve(z);elapsed=time.perf_counter()-start;saved_status=saved[zstr(z)]['joint_status']
    v=verified(M,r)
    rows.append({'manifest':zstr(z),'saved_reference':saved_status,'graph_milp':r['status'],'agree':saved_status==r['status'],'independent_witness':v,'mass':sum(q*j['mass'] for q,j in zip(z,M['catalogue'])),'arcs':r.get('arcs',''),'rows':r.get('rows',''),'solver_status':r.get('solver_status',''),'gap':r.get('gap',''),'elapsed_seconds':round(elapsed,6)})
    if v:feasible.append(r)
assert len(rows)==len(saved) and all(r['agree'] for r in rows)
table('independent_portfolio_parity.csv',rows)
best=min(feasible,key=lambda r:(r['mass'],r['cost'],-F(r['reserve']),r['manifest']))
dump('independent_witness.json',{'solver':best,'checker':verify(M,best)})
dump('all_feasible_witnesses.json',feasible)
print('Independent parity',len(rows),'of',len(rows),'agree;',len(feasible),'checked feasible witnesses; minimum mass',best['mass'],flush=True)
# Comparator analogues on identical core problem. Where constraints are relaxed
# reassess the chosen manifest with full model; no claims of replication.
compar=[]
for name,rr,ee in [('MACS',F(1),F(1,8)),('service only + stock',F(0),F(1)),('closure target only + service',F(1),F(1)),('EDI target only + service',F(0),F(1,8))]:
    o=optimum(M,rr,ee);b=pick(M,o)
    compar.append({'method':name,**compact(o),'full_joint_reevaluation':fullcheck(M,b)})
# Static aggregate inventory (no productive jobs), all declared paths; upper
# bound for a strictly consumables-only view, ignoring storage/temporal order.
def coverage(m,z):
    for leaf,n in m['nodes'].items():
        if n['children']:continue
        d=one_path(m,leaf);available=[l+e for l,e in zip(m['initial_local'],m['initial_external'])]
        required=m['terminal'].copy()
        for q in d['nodes'].values():
            for i in range(len(available)):
                available[i]+=q['supply'][i]-q['loss'][i];required[i]+=sum(v[i] for v in q['demand'].values())
            for j,a in zip(m['catalogue'],z):
                if j['arrival']==q['t'] and j['arrival']<=m['cutoff'] and j['id'] not in q['blocked_cargo']:
                    for i,v in enumerate(j['stock']):available[i]+=a*v
        if any(a<b for a,b in zip(available,required)):return False
    return True
zs=[z for z in catalogue(M) if coverage(M,z)]
if zs:
    z=min(zs,key=lambda z:sum(q*j['mass'] for q,j in zip(z,M['catalogue'])))
    x={'status':'STATIC_SCREEN_PASS','manifest':zstr(z),'mass':sum(q*j['mass'] for q,j in zip(z,M['catalogue'])),'cost':sum(q*j['cost'] for q,j in zip(z,M['catalogue'])),'reserve':'','mass_optima':''}
    joint=Graph(M).solve(z)['status']
else:x={'status':'STATIC_SCREEN_FAIL','manifest':'','mass':'','cost':'','reserve':'','mass_optima':''};joint='NOT_APPLICABLE'
compar.append({'method':'static stock coverage (no production)',**x,'full_joint_reevaluation':joint})
maint=copy.deepcopy(M);maint['catalogue'][3]['max']=0
o=optimum(maint,F(0),F(1));compar.append({'method':'spares/maintenance, fabrication excluded',**compact(o),'full_joint_reevaluation':fullcheck(M,pick(M,o))})
old=json.loads((BASE/'results'/'summary.json').read_text())['greedy_horizon']
compar.append({'method':'saved greedy MAV (no rerun)','status':old['horizon_status'],'manifest':old['z'],'mass':old['mass'],'cost':old['cost'],'reserve':'','mass_optima':'','full_joint_reevaluation':Graph(M).solve(tuple(map(int,old['z'])))['status']})
table('comparators.csv',compar);print('Comparators',len(compar),flush=True)
# Six new deterministic generated stress instances. Apply predeclared changes,
# record exact data and compare to reference solver using same semantics.
rng=random.Random(20261230);variants=[]
for i in range(6):
    m=copy.deepcopy(M)
    # Bounded catalogue repricing; scenario perturbations distinct from prior rows.
    for j in m['catalogue']:j['mass']+=rng.randrange(0,2);j['cost']+=rng.randrange(0,2)
    m['budgets']['mass']=rng.randrange(8,13);m['budgets']['cost']=rng.randrange(11,16)
    if i==0:m['nodes']['f3']['loss'][0]=1
    if i==1:m['nodes']['n3']['supply'][2]=1
    if i==2:m['nodes']['f2']['disabled']=['tool']
    if i==3:m['nodes']['n1']['workers_lost']=['operator']
    if i==4:m['nodes']['f3']['demand']['incumbent_A'][1]=2
    if i==5:m['catalogue'][0]['max']=0;m['nodes']['n2']['qa_fail']=['qualified-fabrication']
    m['title']='Synthetic generated variant '+str(i);variants.append(m)
dump('generated_instances.json',variants)
vr=[]
for i,m in enumerate(variants):
    s=time.perf_counter();old=ref_macs(m,rho,eps);o=optimum(m,rho,eps)
    om=o.get('best',{}).get('mass','');rm=old.get('mass','')
    agree=o['status']==old['status'] and om==rm
    vr.append({'case':i,'reference':old['status'],'reference_mass':rm,'independent':o['status'],'independent_mass':om,'agree':agree,'independent_manifest':zstr(o.get('best',{}).get('manifest',[])),'elapsed_seconds':round(time.perf_counter()-s,6)})
    print('Generated',i,'agreement',agree,'status',o['status'],'mass',om,flush=True)
assert all(r['agree'] for r in vr);table('generated_parity.csv',vr)
# Demonstration: separate optima can falsely certify joint feasibility.
m=separate();special=[]
for name,rr,ee in [('both',F(1),F(0)),('closure-only',F(1),F(1)),('dependency-only',F(0),F(0))]:
    o=optimum(m,rr,ee);b=pick(m,o);special.append({'fixture':'separate optima','constraints':name,**compact(o),'full_joint_reevaluation':Graph(m,F(1),F(0)).solve(b['manifest'])['status'] if b else 'N/A'})
m=clairvoyance()
o=optimum(m);special.append({'fixture':'clairvoyance','constraints':'single causal policy',**compact(o),'full_joint_reevaluation':'FEASIBLE'})
# Outer manifest shared, but separate scenario action policies.
for z in sorted(catalogue(m),key=lambda z:sum(q*j['mass'] for q,j in zip(z,m['catalogue']))):
    if all(Graph(one_path(m,k)).solve(z)['status']=='FEASIBLE' for k in ('a','b')):
        special.append({'fixture':'clairvoyance','constraints':'separate clairvoyant policies','status':'FEASIBLE','manifest':zstr(z),'mass':sum(q*j['mass'] for q,j in zip(z,m['catalogue'])),'cost':sum(q*j['cost'] for q,j in zip(z,m['catalogue'])),'reserve':'','mass_optima':'','full_joint_reevaluation':Graph(m).solve(z)['status']});break
table('counterexample_results.csv',special)
# Additional explicitly post-protocol sensitivity to the model-contract storage
# discrepancy; keep base and changed capacity settings separately identified.
strictrows=[]
for name,instance,strict in [('reference immediate spill',M,False),('strict pre-disposal capacity',M,True),('strict with enlarged synthetic capacity',dict(M,capacity=[30]*len(M['commodities'])),True)]:
    if name=='reference immediate spill':
        o={'status':'FEASIBLE','best':best,'mass_optima':sum(x['mass']==best['mass'] for x in feasible)}
    else:o=optimum(instance,strict=strict)
    strictrows.append({'case':name,**compact(o)})
table('storage_semantics.csv',strictrows)
print('Storage semantics',strictrows,flush=True)
# Actual dynamic model over the requested finite horizons, deliberately sparse.
long=[]
for T in (30,180,780,1825,3650):
    m=long_case(T);s=time.perf_counter();r=Graph(m).optimize(time_limit=30,max_arcs=500000);b=r.get('best',{})
    checked=verified(m,b) if b else False
    receipt={'horizon_days':T,'status':r['status'],'mass':b.get('mass',''),'arcs':b.get('arcs',''),'rows':b.get('rows',''),'verified':checked,'right_censored':checked,'elapsed_seconds':round(time.perf_counter()-s,6),'policy_sha256':hashlib.sha256(json.dumps(b.get('policy',{}),sort_keys=True,separators=(',',':')).encode()).hexdigest() if b else ''}
    long.append(receipt);print('Long horizon',receipt,flush=True)
table('long_horizon.csv',long)
dump('summary.json',{'scope':'bounded synthetic graph MACS, not full ACVM V2 or physical verification','baseline_cases':len(rows),'baseline_agreement':sum(r['agree'] for r in rows),'independently_verified_baseline_policies':len(feasible),'baseline_minimum':{k:best[k] for k in ('manifest','mass','cost','reserve','arcs','rows','gap')},'generated_cases':len(vr),'generated_agreement':sum(r['agree'] for r in vr),'comparators':compar,'counterexamples':special,'storage_semantics':strictrows,'long_horizons':long})
