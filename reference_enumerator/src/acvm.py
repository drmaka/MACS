"""ACVM V2 finite, integer-time reference model. Synthetic data only.
This enumerator solves the explicitly bounded discrete model, not arbitrary MILPs.
"""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product, combinations
from collections import Counter
import json

class Unknown(ValueError): pass
class Violation(ValueError): pass

def check_int(x, name, minimum=0):
    if type(x) is not int or x < minimum:
        raise Unknown(f'{name}: expected integer >= {minimum}')

def validate(m):
    required = ('commodities','initial_local','initial_external','capacity','floor',
                'terminal','weights','assets','workers','recipes','catalogue',
                'nodes','root','horizon','replacement','cutoff','budgets')
    for k in required:
        if k not in m or m[k] is None: raise Unknown(f'missing {k}')
    c=m['commodities']; n=len(c)
    if not n or len(set(c))!=n: raise Unknown('commodity list')
    def vec(x, label):
        if not isinstance(x,list) or len(x)!=n: raise Unknown(label)
        for i,v in enumerate(x): check_int(v,f'{label}[{i}]')
    for k in ('initial_local','initial_external','capacity','floor','terminal','weights','replacement'):
        vec(m[k],k)
    if any(w<=0 for w in m['weights']): raise Unknown('weights positive')
    for i in range(n):
        if m['floor'][i]>m['capacity'][i] or m['terminal'][i]>m['capacity'][i]: raise Unknown('floor above capacity')
        if m['initial_local'][i]+m['initial_external'][i]>m['capacity'][i]: raise Unknown('initial stock above capacity')
    check_int(m['horizon'],'horizon',1); check_int(m['cutoff'],'cutoff')
    for k in ('mass','volume','cost'): check_int(m['budgets'].get(k),k)
    for k,v in m['assets'].items(): check_int(v,'asset count')
    if not isinstance(m['workers'],dict): raise Unknown('workers')
    for w,skills in m['workers'].items():
        if not isinstance(skills,list) or not all(isinstance(s,str) for s in skills): raise Unknown('skills')
    for r in m['recipes']:
        for k in ('id','input','output','duration','assets','skills','qa','install'):
            if k not in r or r[k] is None: raise Unknown('recipe '+str(r.get('id'))+' '+k)
        vec(r['input'],'recipe input');vec(r['output'],'recipe output')
        check_int(r['duration'],'duration',1)
        if type(r['qa']) is not bool: raise Unknown('QA must be known')
        for k,v in r['assets'].items(): check_int(v,'recipe asset')
        for k,v in r['install'].items(): check_int(v,'installed asset')
        if not isinstance(r['skills'],list): raise Unknown('recipe skills')
    if len({r['id'] for r in m['recipes']})!=len(m['recipes']): raise Unknown('duplicate recipe')
    for j in m['catalogue']:
        for k in ('id','mass','volume','cost','max','arrival','stock','assets'):
            if k not in j or j[k] is None: raise Unknown('cargo '+k)
        for k in ('mass','volume','cost','max','arrival'): check_int(j[k],k,1 if k=='mass' else 0)
        vec(j['stock'],'cargo stock')
        for k,v in j['assets'].items(): check_int(v,'cargo asset')
    if len({j['id'] for j in m['catalogue']})!=len(m['catalogue']): raise Unknown('duplicate cargo')
    seen=set()
    def tree(k,t):
        if k in seen or k not in m['nodes']: raise Unknown('not a rooted tree')
        seen.add(k); q=m['nodes'][k]
        for f in ('t','children','supply','loss','disabled','workers_lost','qa_fail','blocked_cargo','demand'):
            if f not in q or q[f] is None: raise Unknown(f'node {k} {f}')
        if q['t']!=t or t>=m['horizon']: raise Unknown('node time')
        vec(q['supply'],'local supply');vec(q['loss'],'stock loss')
        if not q['demand']: raise Unknown('missing entitlement')
        for v in q['demand'].values(): vec(v,'demand')
        for a,v in q.get('asset_loss',{}).items():check_int(v,'loss')
        if any(w not in m['workers'] for w in q['workers_lost']): raise Unknown('unknown worker')
        if (t==m['horizon']-1)!= (not q['children']): raise Unknown('leaves must equal horizon')
        for ch in q['children']:tree(ch,t+1)
    tree(m['root'],0)
    if seen!=set(m['nodes']):raise Unknown('unreachable nodes')
    for i,d in enumerate(m['replacement']):
        if d and (m['initial_local'][i] or any(q['supply'][i] for q in m['nodes'].values())):
            raise Unknown('replacement eligibility requires zero initial/exogenous local replacement stock')
    if not any(any(sum(v)>0 for v in n['demand'].values()) for n in m['nodes'].values()): raise Unknown('zero total service')
    return m

def matching(skills, workers):
    """Exact unit-job/worker bipartite matching; none if no injective assignment."""
    order=sorted(enumerate(skills),key=lambda ix:sum(ix[1] in s for s in workers.values()))
    def rec(k,used,assign):
        if k==len(order):return dict(assign)
        i,skill=order[k]
        for w in sorted(workers):
            if w not in used and skill in workers[w]:
                ans=rec(k+1,used|{w},assign+[(str(i),w)])
                if ans is not None:return ans
        return None
    return rec(0,set(),[])

@dataclass(frozen=True)
class Job:
    recipe:int
    due:int
    external:bool
@dataclass(frozen=True)
class State:
    local:tuple
    ext:tuple
    assets:tuple
    workers:tuple
    jobs:tuple=()
    consumption:int=0
    external:int=0
    imports:int=0

def inventory(state):return tuple(a+b for a,b in zip(state.local,state.ext))

class Engine:
    def __init__(self,m,ablate=()):
        self.m=validate(m); self.ablate=frozenset(ablate);self.n=len(m['commodities'])
        self.asset_keys=tuple(sorted(set(m['assets'])|{a for r in m['recipes'] for a in list(r['assets'])+list(r['install'])}|{a for j in m['catalogue'] for a in j['assets']}))
        self.ai={a:i for i,a in enumerate(self.asset_keys)}
        self.stats=Counter()
    def initial(self):
        return State(tuple(self.m['initial_local']),tuple(self.m['initial_external']),tuple(self.m['assets'].get(a,0) for a in self.asset_keys),tuple(sorted(self.m['workers'])))
    def resources(self,s):
        return {a:s.assets[i] for i,a in enumerate(self.asset_keys)}
    def stock_add(self,s,amount,ext):
        # Finite capacity. Overflow deterministically discards external first.
        lx=list(s.local);ex=list(s.ext)
        dest=ex if ext else lx
        for i,v in enumerate(amount):
            dest[i]+=v
            surplus=max(0,lx[i]+ex[i]-self.m['capacity'][i])
            d=min(surplus,ex[i]);ex[i]-=d;lx[i]-=surplus-d
        return replace(s,local=tuple(lx),ext=tuple(ex))
    def withdraw(self,s,amount,service=False,local_only=False):
        lx=list(s.local);ex=list(s.ext);taint=False;W=E=0
        for i,v in enumerate(amount):
            if lx[i]+(0 if local_only else ex[i])<v:raise Violation('stock')
            p=min(v,lx[i]);lx[i]-=p;q=v-p;ex[i]-=q
            if q:taint=True
            if service: W+=v*self.m['weights'][i];E+=q*self.m['weights'][i]
        return replace(s,local=tuple(lx),ext=tuple(ex),consumption=s.consumption+W,external=s.external+E),taint
    def floors(self,s,which='floor'):
        if any(a<b for a,b in zip(inventory(s),self.m[which])): raise Violation(which)
    def add_assets(self,s,amount,factor=1):
        v=list(s.assets)
        for a,q in amount.items():
            if a in self.ai:v[self.ai[a]]=max(0,v[self.ai[a]]+factor*q)
        return replace(s,assets=tuple(v))
    def prepare(self,s,node,z):
        t=node['t']; self.floors(s)
        # Events observed at node, all before current decisions: landed cargo (if allowed)
        # then persistent failures/staff loss, local exogenous supply, job completion, service.
        for j,q in zip(self.m['catalogue'],z):
            if j['arrival']==t and q and j['id'] not in node['blocked_cargo']:
                if t>self.m['cutoff']:raise Violation('post-cutoff arrival')
                s=self.stock_add(s,[a*q for a in j['stock']],True)
                s=self.add_assets(s,j['assets'],q);s=replace(s,imports=s.imports+j['mass']*q)
        s=self.add_assets(s,node.get('asset_loss',{}),-1)
        s=replace(s,workers=tuple(w for w in s.workers if w not in node['workers_lost']))
        s,_=self.withdraw(s,node['loss'])
        s=self.stock_add(s,node['supply'],False)
        remaining=[]
        # Conservative shared failure rule: if simultaneous occupied capacity
        # is lost, cancel every job drawing on the now-overcommitted asset.
        occupied=Counter()
        for job in s.jobs: occupied.update(self.m['recipes'][job.recipe]['assets'])
        bad={a for a,v in occupied.items() if v>self.resources(s).get(a,0)}|set(node['disabled'])
        for job in s.jobs:
            r=self.m['recipes'][job.recipe];a=self.resources(s)
            alive=all(a.get(k,0)>=v and k not in bad for k,v in r['assets'].items())
            if not alive:continue # failed job, no usable output
            if job.due==t:
                if r['qa'] and r['id'] not in node['qa_fail']:
                    s=self.stock_add(s,r['output'],job.external)
                    s=self.add_assets(s,r['install'])
                continue
            remaining.append(job)
        s=replace(s,jobs=tuple(remaining))
        self.floors(s)
        # Every entitlement paid separately; no bypass by aggregate allocation.
        for group,demand in sorted(node['demand'].items()):
            s,_=self.withdraw(s,demand,service=True)
            self.floors(s)
        return s
    def actions(self,s,node):
        active=list(s.jobs)
        available=self.resources(s)
        for a in node['disabled']:
            if a in available:available[a]=0
        workers={w:self.m['workers'][w] for w in s.workers}
        n=len(self.m['recipes'])
        # Each candidate job can start at most once per interval. No start whose
        # completion is beyond the evaluated horizon (free disposal of no job).
        candidates=[i for i,r in enumerate(self.m['recipes']) if node['t']+ (1 if 'instant_jobs' in self.ablate else r['duration'])<self.m['horizon']]
        for k in range(len(candidates)+1):
            for ids in combinations(candidates,k):
                need=Counter();skills=[]
                for i in [j.recipe for j in active]+list(ids):
                    r=self.m['recipes'][i];need.update(r['assets']);skills.extend(r['skills'])
                if any(v>available.get(a,0) for a,v in need.items()):continue
                match=matching(skills,workers)
                if match is None and 'staff_relaxed' not in self.ablate:continue
                dest=s;new=list(active)
                try:
                    for i in ids:
                        r=self.m['recipes'][i];dest,taint=self.withdraw(dest,r['input'])
                        if 'seed_untracked' in self.ablate:taint=False
                        new.append(Job(i,node['t']+(1 if 'instant_jobs' in self.ablate else r['duration']),taint))
                        self.floors(dest)
                except Violation:continue
                yield ids,replace(dest,jobs=tuple(new)),match
    def validate_portfolio(self,z,budgets=None):
        if len(z)!=len(self.m['catalogue']):raise Unknown('manifest dimension')
        for q,j in zip(z,self.m['catalogue']):
            check_int(q,'cargo quantity')
            if q>j['max']:raise Violation('catalogue max')
        limits=budgets or self.m['budgets']
        for k in ('mass','volume','cost'):
            if sum(q*j[k] for q,j in zip(z,self.m['catalogue']))>limits[k]:raise Violation('budget '+k)
    def terminal(self,s,rho):
        self.floors(s,'terminal')
        D=self.m['replacement']; delivered=[]
        for i,d in enumerate(D):
            # Qualified replacement counted only when locally eligible stock can be
            # retired/delivered in addition to required terminal stock.
            delivered.append(min(d,s.local[i],max(0,inventory(s)[i]-self.m['terminal'][i])))
        fractions=[Q(a,b) for a,b in zip(delivered,D) if b]
        ric=min(fractions) if fractions else None
        if s.consumption<=0:raise Unknown('EDI denominator zero')
        edi=Q(s.external,s.consumption) if 'seed_untracked' not in self.ablate else Q(0)
        if rho is not None and (ric is None or ric<rho):raise Violation('closure target')
        post,_=self.withdraw(s,delivered,local_only=True)
        self.floors(post,'terminal')
        return ric,edi,delivered,post
    def solve(self,z,mode='joint',rho=Q(1),epsilon=Q(1),budgets=None):
        z=tuple(z);self.stats.clear()
        try:self.validate_portfolio(z,budgets)
        except Violation as e:return {'status':'INFEASIBLE','reason':str(e),'nodes':0}
        except Unknown as e:return {'status':'INDETERMINATE','reason':str(e),'nodes':0}
        if mode not in ('joint','horizon','rici','edi'):raise ValueError(mode)
        if mode=='joint' and ((rho is not None and not 0<=rho<=1) or not 0<=epsilon<=1):raise ValueError('target')
        if mode in ('joint','rici') and rho is not None and not any(self.m['replacement']):return {'status':'INDETERMINATE','reason':'replacement demand empty'}
        def record_state(s):
            return {'local':list(s.local),'external':list(s.ext),'assets':self.resources(s),'workers':list(s.workers),'jobs':[[self.m['recipes'][j.recipe]['id'],j.due,j.external] for j in s.jobs],'service_weight':s.consumption,'external_service_weight':s.external,'landed_mass':s.imports}
        @lru_cache(None)
        def rec(key,s):
            self.stats['states']+=1
            node=self.m['nodes'][key];t=node['t']
            try:ready=self.prepare(s,node,z)
            except Violation as e:
                return (Q(t),{'node':key,'failure':str(e)}) if mode=='horizon' else (None,None)
            best=None; bw=None
            for ids,nexts,assign in self.actions(ready,node):
                self.stats['actions']+=1
                w={'node':key,'start':[self.m['recipes'][i]['id'] for i in ids],'workers':assign,'after':record_state(nexts)}
                if node['children']:
                    children=[rec(ch,nexts) for ch in node['children']]
                    scores=[a for a,b in children]
                    if any(a is None for a in scores):continue
                    score=min(scores);w['children']=[b for a,b in children]
                else:
                    if mode=='horizon':
                        score=Q(t+1)
                    else:
                        try:r,e,d,final=self.terminal(nexts,rho if mode=='joint' else None)
                        except Violation:continue
                        if mode=='joint' and e>epsilon:continue
                        if mode=='rici' and r is None:continue
                        score=Q(1) if mode=='joint' else r if mode=='rici' else 1-e
                        w['terminal']={'rici':str(r) if r is not None else None,'edi':str(e),'replacement':d,'after':record_state(final)}
                if best is None or score>best:
                    best,bw=score,w
                    if mode=='joint' or (mode=='horizon' and score==self.m['horizon']) or (mode in ('rici','edi') and score==1):break
            if best is None and mode=='horizon':
                return Q(t),{'node':key,'failure':'no admissible action'}
            return best,bw
        try:score,w=rec(self.m['root'],self.initial())
        except Unknown as e:return {'status':'INDETERMINATE','reason':str(e),'states':self.stats['states']}
        if score is None:return {'status':'INFEASIBLE','states':self.stats['states'],'actions':self.stats['actions']}
        if mode=='edi':score=1-score
        return {'status':'FEASIBLE','value':str(score),'censored':mode=='horizon' and score==self.m['horizon'],'witness':w,'states':self.stats['states'],'actions':self.stats['actions']}
    def verify(self,z,w,rho=Q(1),epsilon=Q(1),budgets=None):
        """Replay a submitted joint witness, checking declared states, assignments,
        path completeness and terminal constraints. Independent of optimiser search."""
        try:
            self.validate_portfolio(z,budgets)
            def replay(key,state,receipt):
                if receipt.get('node')!=key or 'failure' in receipt:return False
                node=self.m['nodes'][key];ready=self.prepare(state,node,z)
                ids=tuple(i for i,r in enumerate(self.m['recipes']) if r['id'] in receipt.get('start',[]))
                if len(ids)!=len(receipt.get('start',[])):return False
                match=[(ns,a) for cand,ns,a in self.actions(ready,node) if cand==ids]
                if len(match)!=1:return False
                ns,assign=match[0]; # validate chosen feasible assignment (canonical reference)
                if receipt.get('workers')!=assign:return False
                rr=receipt.get('after',{})
                if rr!={'local':list(ns.local),'external':list(ns.ext),'assets':self.resources(ns),'workers':list(ns.workers),'jobs':[[self.m['recipes'][j.recipe]['id'],j.due,j.external] for j in ns.jobs],'service_weight':ns.consumption,'external_service_weight':ns.external,'landed_mass':ns.imports}:return False
                ch=receipt.get('children',[])
                if node['children']:
                    if len(ch)!=len(node['children']):return False
                    return all(replay(k,ns,r) for k,r in zip(node['children'],ch))
                if ch:return False
                r,e,d,final=self.terminal(ns,rho)
                terminal=receipt.get('terminal',{})
                expected={'local':list(final.local),'external':list(final.ext),'assets':self.resources(final),'workers':list(final.workers),'jobs':[[self.m['recipes'][j.recipe]['id'],j.due,j.external] for j in final.jobs],'service_weight':final.consumption,'external_service_weight':final.external,'landed_mass':final.imports}
                return e<=epsilon and terminal=={'rici':str(r) if r is not None else None,'edi':str(e),'replacement':d,'after':expected}
            return replay(self.m['root'],self.initial(),w)
        except (Violation,Unknown,KeyError,TypeError,AttributeError):return False

def portfolios(m,budgets=None):
    limits=budgets or m['budgets']
    for z in product(*(range(j['max']+1) for j in m['catalogue'])):
        if all(sum(q*j[k] for q,j in zip(z,m['catalogue']))<=limits[k] for k in ('mass','volume','cost')):
            yield z

def cost(m,z,k='mass'):
    return sum(q*j[k] for q,j in zip(z,m['catalogue']))
def macs(m,rho=Q(1),epsilon=Q(1),budgets=None,ablate=()):
    eng=Engine(m,ablate);order=sorted(portfolios(m,budgets),key=lambda z:(cost(m,z),cost(m,z,'cost'),cost(m,z,'volume'),z))
    checked=0;unknown=0;states=0;best=[];primary=None
    for z in order:
        if primary is not None and cost(m,z)>primary:break
        out=eng.solve(z,'joint',rho,epsilon,budgets);checked+=1;states+=out.get('states',0)
        if out['status']=='INDETERMINATE':unknown+=1
        if out['status']=='FEASIBLE':
            if not eng.verify(z,out['witness'],rho,epsilon,budgets):raise AssertionError('witness replay failed')
            primary=cost(m,z);best.append((z,out))
    if not best:return {'status':'INDETERMINATE' if unknown else 'INFEASIBLE','checked':checked,'states':states,'unknown':unknown}
    z,out=min(best,key=lambda p:(cost(m,p[0],'cost'),cost(m,p[0],'volume'),p[0]))
    return {'status':'FEASIBLE' if not unknown else 'FEASIBLE_NOT_CERTIFIED_OPTIMAL','mass':primary,'z':list(z),'mass_optima':len(best),'checked':checked,'states':states,'unknown':unknown,'witness':out['witness']}
def read(path):
    with open(path,encoding='utf8') as f:return json.load(f)
