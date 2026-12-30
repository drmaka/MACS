"""Systematic synthetic evaluation; run from any working directory."""
import copy,csv,json,sys
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from acvm import Engine,macs,portfolios,cost,read,Unknown
M=read(ROOT/'data'/'benchmark.json');R=ROOT/'results';R.mkdir(exist_ok=True)
rho=Q(1);eps=Q(1,8);zero=(0,)*len(M['catalogue'])
def dump(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n')
def csvout(n,rows):
    with (R/n).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def flat(r):return {k:v for k,v in r.items() if k!='witness'}
def zstr(z):return ''.join(map(str,z))
eng=Engine(M);allz=list(portfolios(M));rows=[]
for z in allz:
    row={'z':zstr(z),**{k:cost(M,z,k) for k in ('mass','volume','cost')}}
    for mode in ('horizon','rici','edi','joint'):
        o=eng.solve(z,mode,rho,eps)
        row[mode+'_status']=o['status'];row[mode+'_value']=o.get('value','')
        if mode=='horizon':row['horizon_censored']=o.get('censored',False)
        if mode=='joint' and o['status']=='FEASIBLE':assert eng.verify(z,o['witness'],rho,eps)
    rows.append(row)
csvout('portfolios.csv',rows)
feasible=[r for r in rows if r['joint_status']=='FEASIBLE']
best=macs(M,rho,eps);assert best['status']=='FEASIBLE';dump('macs_witness.json',best)
costbest=min(feasible,key=lambda r:(r['cost'],r['mass'],r['volume'],r['z']))
massbest=min(feasible,key=lambda r:(r['mass'],r['cost'],r['volume'],r['z']))
c=np.array([r['mass'] for r in feasible],dtype=float)
opt=milp(c,integrality=np.ones(len(c)),bounds=Bounds(0,1),constraints=LinearConstraint(np.ones((1,len(c))),1,1))
assert opt.success and abs(opt.fun-best['mass'])<1e-8
# Greedy maximizes singleton gain per mass, stalling when no positive gain.
byz={r['z']:r for r in rows}; z=list(zero);trace=[]
while True:
    base=int(byz[zstr(z)]['horizon_value']);cands=[]
    for i,j in enumerate(M['catalogue']):
        if z[i]>=j['max']:continue
        nz=z.copy();nz[i]+=1;r=byz.get(zstr(nz))
        if r:
            gain=Q(int(r['horizon_value'])-base,j['mass'])
            if gain>0:cands.append((gain,-j['mass'],-i,nz))
    if not cands:break
    chosen=max(cands);z=chosen[-1];trace.append({'z':zstr(z),'MAV':str(chosen[0])})
cons=[r for r in rows if r['z'][2:]=='0000']
consbest=max(cons,key=lambda r:(int(r['horizon_value']),-r['mass'],-r['cost']))
def comp(z1,z2):
    za=list(zero);zb=list(zero);zab=list(zero);za[z1]=1;zb[z2]=1;zab[z1]=zab[z2]=1
    h=lambda z:int(byz[zstr(z)]['horizon_value'])
    j=lambda z:int(byz[zstr(z)]['joint_status']=='FEASIBLE')
    return {'a':M['catalogue'][z1]['id'],'b':M['catalogue'][z2]['id'],'horizon_CAI':h(zab)-h(za)-h(zb)+h(zero),'joint_indicator_CAI':j(zab)-j(za)-j(zb)+j(zero)}
dump('summary.json',{'scope':'synthetic bounded model only','n_portfolios':len(rows),'joint_feasible':len(feasible),'mass_best':massbest,'cost_best':costbest,'empty':byz[zstr(zero)],'consumables_only_horizon_best':consbest,'greedy_horizon':byz[zstr(z)],'greedy_trace':trace,'pair_complementarity':comp(2,3),'milp_selector':{'status':opt.message,'objective':float(opt.fun),'n_precomputed_feasible':len(c)}})
front=[]
for b in range(11):
    sub=[r for r in rows if r['mass']<=b];h=max(sub,key=lambda r:(int(r['horizon_value']),-r['mass'],-r['cost'],r['z']))
    jf=[r for r in sub if r['joint_status']=='FEASIBLE']
    front.append({'mass_cap':b,'best_robust_horizon':h['horizon_value'],'censored':h['horizon_censored'],'horizon_manifest':h['z'],'joint_feasible':bool(jf),'min_joint_cost':min([r['cost'] for r in jf],default='')})
csvout('budget_frontier.csv',front)
stresses=[]
def eval_case(name,modify,ablate=()):
    m=copy.deepcopy(M);modify(m)
    r=macs(m,rho,eps,ablate=ablate)
    fixed=Engine(m,ablate).solve(best['z'],'joint',rho,eps)
    stresses.append({'case':name,'status':r['status'],'mass':r.get('mass',''),'manifest':zstr(r.get('z',[])),'fixed_base_manifest':fixed['status'],'checked':r.get('checked',''),'states':r.get('states','')})
def each(m,fun):
    for n in m['nodes'].values():fun(n)
eval_case('water interruption f2 onward',lambda m:[m['nodes'][k]['supply'].__setitem__(1,0) for k in ['f2','f3','f4']])
eval_case('tool delayed beyond cutoff',lambda m:m['catalogue'][2].__setitem__('arrival',1))
eval_case('tool blocked at landing',lambda m:m['nodes']['n0']['blocked_cargo'].append('tool'))
eval_case('double controller loss',lambda m:m['nodes']['f2']['asset_loss'].__setitem__('controller',2))
eval_case('maker lost at day 2',lambda m:m['nodes']['f2']['workers_lost'].append('maker'))
eval_case('qualification failure after t=1',lambda m:each(m,lambda n:n['qa_fail'].append('qualified-fabrication') if n['t']>=1 else None))
eval_case('fabrication duration two',lambda m:m['recipes'][1].__setitem__('duration',2))
eval_case('higher terminal oxygen reserve',lambda m:m['terminal'].__setitem__(0,3))
eval_case('increased incumbent demand',lambda m:each(m,lambda n:n['demand']['incumbent_B'].__setitem__(0,2)))
eval_case('staff relaxed under maker loss (invalid ablation)',lambda m:m['nodes']['f2']['workers_lost'].append('maker'),('staff_relaxed',))
eval_case('duration shortened (invalid ablation)',lambda m:m['recipes'][1].__setitem__('duration',2),('instant_jobs',))
eval_case('external provenance ignored (invalid ablation)',lambda m:None,('seed_untracked',))
csvout('stress.csv',stresses)
exp=[]
for n in range(3):
    m=copy.deepcopy(M)
    for k in range(n):each(m,lambda q:q['demand'].__setitem__('new_'+str(k),[1,1,0,0,0]))
    r=macs(m,rho,eps)
    exp.append({'extra_entitlements':n,'status':r['status'],'mass':r.get('mass',''),'manifest':zstr(r.get('z',[]))})
csvout('expansion.csv',exp)
sens=[]
for r in [Q(1,2),Q(1)]:
    for e in [Q(0),Q(1,8),Q(1,2),Q(1)]:
        b=macs(M,r,e);sens.append({'rho':str(r),'epsilon':str(e),'status':b['status'],'mass':b.get('mass',''),'manifest':zstr(b.get('z',[]))})
csvout('thresholds.csv',sens)
long=[]
for T in (30,180,780,1825,3650):
    for rate in (4,44,0):
        h=Q(120,rate) if rate else None
        long.append({'horizon':T,'deficit':rate,'reported_time':str(min(h,Q(T)) if h is not None else T),'right_censored':h is None or h>Q(T)})
csvout('analytic_horizon.csv',long)
# Native TikZ/PGFPlots source, no compiled paper or PDF.
fig=ROOT/'figures';fig.mkdir(exist_ok=True)
coords=' '.join(f"({x['mass_cap']},{x['best_robust_horizon']})" for x in front)
(fig/'budget_horizon.tex').write_text('% Synthetic experimental data, PGFPlots required.\n'+r'\begin{tikzpicture}\begin{axis}[xlabel={Mass budget (toy units)},ylabel={Robust horizon (days)},xmin=0,xmax=10,ymin=0,ymax=5.5,grid=major]'+ '\n'+r'\addplot+[mark=*] coordinates {'+coords+'};\n'+r'\end{axis}\end{tikzpicture}'+'\n')
print('Enumerated',len(rows),'allowed manifests;',len(feasible),'joint feasible; exact mass',best['mass'],'MILP selector agrees.')
print('Stress rows:',len(stresses),'expansion rows:',len(exp),'thresholds:',len(sens),'analytic rows:',len(long))
