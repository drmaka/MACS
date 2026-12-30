"""Independent reachable-state graph + MILP. Does not import reference engine.
No backward feasibility preclassification. Binary hyperarc enforces one
decision at a shared information node and sends the state to EACH child.
"""
from dataclasses import dataclass
from itertools import combinations
from collections import defaultdict,Counter
from fractions import Fraction as F
from math import lcm
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import coo_matrix
from schema import model_check,manifest_check,targets,catalogue,DataError

class Blocked(Exception):pass
@dataclass(frozen=True)
class S:
    l:tuple; e:tuple; a:tuple; w:tuple; jobs:tuple; ext:int=0; total:int=0; landed:int=0

class Graph:
    def __init__(self,m,rho=F(1),eps=F(1,8),strict=False):
        self.m=model_check(m);targets(rho,eps);self.rho=F(rho);self.eps=F(eps);self.strict=strict
        self.ak=tuple(sorted(m['assets']));self.n=len(m['commodities']);self.rec=m['recipes']
        self.scale=lcm(*(max(1,c) for c in m['capacity']))
    def initial(self): 
        m=self.m;return S(tuple(m['initial_local']),tuple(m['initial_external']),tuple(m['assets'][k] for k in self.ak),tuple(sorted(m['workers'])),())
    def freeze(self,L,E,A,W,J,X,C,I):return S(tuple(L),tuple(E),tuple(A[k] for k in self.ak),tuple(sorted(W)),tuple(J),X,C,I)
    def floors(self,L,E,k='floor'):
        if any(l+e<b for l,e,b in zip(L,E,self.m[k])):raise Blocked
    def add(self,L,E,v,external):
        for i,a in enumerate(v):
            (E if external else L)[i]+=a
            spill=max(0,L[i]+E[i]-self.m['capacity'][i])
            if spill and self.strict:raise Blocked
            d=min(spill,E[i]);E[i]-=d;L[i]-=spill-d
    def drain(self,L,E,v):
        ext=[]
        for i,q in enumerate(v):
            if L[i]+E[i]<q:raise Blocked
            d=min(L[i],q);L[i]-=d;E[i]-=q-d;ext.append(q-d)
        return ext
    def observed(self,s,node,z):
        L=list(s.l);E=list(s.e);A=dict(zip(self.ak,s.a));W=set(s.w);X=s.ext;C=s.total;I=s.landed
        self.floors(L,E)
        for j,q in zip(self.m['catalogue'],z):
            if q and j['arrival']==node['t'] and j['id'] not in node['blocked_cargo']:
                if node['t']>self.m['cutoff']:raise Blocked
                self.add(L,E,[q*v for v in j['stock']],True);I+=j['mass']*q
                for a,v in j['assets'].items():A[a]+=q*v
        for a,v in node.get('asset_loss',{}).items():A[a]=max(0,A[a]-v)
        W.difference_update(node['workers_lost']);self.drain(L,E,node['loss']);self.add(L,E,node['supply'],False)
        booked=Counter()
        for j,_,_ in s.jobs:booked.update(self.rec[j]['assets'])
        unavailable=set(node['disabled'])|{a for a,v in booked.items() if A[a]<v}
        J=[]
        for j,due,external in s.jobs:
            r=self.rec[j]
            if any(a in unavailable or A[a]<v for a,v in r['assets'].items()):continue
            if due==node['t']:
                if r['qa'] and r['id'] not in node['qa_fail']:
                    self.add(L,E,r['output'],external)
                    for a,v in r['install'].items():A[a]+=v
            else:J.append((j,due,external))
        self.floors(L,E)
        for _,d in sorted(node['demand'].items()):
            e=self.drain(L,E,d)
            X+=sum(a*b for a,b in zip(e,self.m['weights']));C+=sum(a*b for a,b in zip(d,self.m['weights']))
            self.floors(L,E)
        return self.freeze(L,E,A,W,J,X,C,I)
    def staff(self,skills,workers):
        # Independent Boolean bitmask DP for injective skill-slot assignment.
        if len(skills)>len(workers):return False
        masks={0}
        for skill in skills:
            masks={u|(1<<i) for u in masks for i,w in enumerate(workers) if not u&(1<<i) and skill in self.m['workers'][w]}
            if not masks:return False
        return True
    def actions(self,s,node):
        pool=[i for i,r in enumerate(self.rec) if node['t']+r['duration']<self.m['horizon']]
        A=dict(zip(self.ak,s.a));blocked=set(node['disabled'])
        for k in range(len(pool)+1):
            for ids in combinations(pool,k):
                slots=[];booked=Counter()
                for j in [j for j,_,_ in s.jobs]+list(ids):
                    booked.update(self.rec[j]['assets']);slots+=self.rec[j]['skills']
                if any(v> (0 if a in blocked else A[a]) for a,v in booked.items()) or not self.staff(slots,s.w):continue
                L=list(s.l);E=list(s.e);J=list(s.jobs)
                try:
                    for j in ids:
                        r=self.rec[j];taint=any(self.drain(L,E,r['input']))
                        J.append((j,node['t']+r['duration'],taint));self.floors(L,E)
                except Blocked:continue
                yield ids,self.freeze(L,E,A,s.w,J,s.ext,s.total,s.landed)
    def terminal(self,s):
        m=self.m;self.floors(s.l,s.e,'terminal')
        if any(dict(zip(self.ak,s.a))[k]<v for k,v in m.get('terminal_assets',{}).items()):raise Blocked
        d=[min(q,l,max(0,l+e-b)) for q,l,e,b in zip(m['replacement'],s.l,s.e,m['terminal'])]
        r=min(F(x,q) for x,q in zip(d,m['replacement']) if q)
        if not s.total:raise Blocked
        e=F(s.ext,s.total)
        if r<self.rho or e>self.eps:raise Blocked
        margin=min((l+x-y-b)*(self.scale//max(1,c)) for l,x,y,b,c in zip(s.l,s.e,d,m['terminal'],m['capacity']))
        return margin,{'rici':str(r),'edi':str(e),'replacement':d,'reserve':str(F(margin,self.scale))}
    def solve(self,z,*,maximize_reserve=True,time_limit=30,max_arcs=500000):
        if not manifest_check(self.m,z):return {'status':'INFEASIBLE','reason':'budget'}
        if maximize_reserve and self.scale>1000000:return {'status':'UNKNOWN','reason':'reserve coefficient scale exceeds declared numerical bound'}
        m=self.m;root=m['root'];initial=self.initial();states={root:{initial:None}};arcs=[];rows={};rhs=[];ri=[];ci=[];vv=[]
        def row(k,s):
            key=(k,s)
            if key not in rows:rows[key]=len(rhs);rhs.append(1 if k==root else 0)
            return rows[key]
        def coef(r,c,v):ri.append(r);ci.append(c);vv.append(v)
        for k in sorted(m['nodes'],key=lambda k:m['nodes'][k]['t']):
            q=m['nodes'][k]
            for s in states.pop(k,{}):
                r=row(k,s)
                try:p=self.observed(s,q,z)
                except Blocked:continue
                for ids,w in self.actions(p,q):
                    terminal=None
                    if not q['children']:
                        try:terminal=self.terminal(w)
                        except Blocked:continue
                    j=len(arcs);arcs.append((k,s,ids,w,terminal));coef(r,j,1)
                    if len(arcs)>max_arcs:return {'status':'UNKNOWN','reason':'arc cap','arcs':len(arcs)}
                    for ch in q['children']:
                        states.setdefault(ch,{})[w]=None
                        coef(row(ch,w),j,-1)
        if not arcs:return {'status':'INFEASIBLE','arcs':0,'rows':len(rhs)}
        # Every root-to-leaf policy must use selected actions; auxiliary integer
        # reserve r bounded above by each selected leaf arc's scaled slack.
        n=len(arcs);lo=list(rhs);hi=list(rhs);scale=self.scale
        if maximize_reserve:
            for j,a in enumerate(arcs):
                if a[-1] is not None:
                    rr=len(lo);lo.append(-np.inf);hi.append(scale)
                    coef(rr,n,1);coef(rr,j,scale-a[-1][0])
        nv=n+int(maximize_reserve)
        mat=coo_matrix((np.array(vv,dtype=float),(np.array(ri,dtype=np.int32),np.array(ci,dtype=np.int32))),shape=(len(lo),nv)).tocsc()
        obj=np.zeros(nv);upper=np.ones(nv)
        if maximize_reserve:obj[-1]=-1;upper[-1]=scale
        result=milp(obj,integrality=np.ones(nv),bounds=Bounds(np.zeros(nv),upper),
            constraints=LinearConstraint(mat,np.array(lo),np.array(hi)),options={'time_limit':time_limit,'mip_rel_gap':0.0})
        info={'arcs':n,'rows':len(lo),'solver_status':int(result.status),'message':str(result.message)}
        if result.status==2:return {'status':'INFEASIBLE',**info}
        if not result.success:return {'status':'UNKNOWN',**info}
        chosen=[arcs[i] for i in range(n) if result.x[i]>.5]
        if len(chosen)!=len(m['nodes']) or len({a[0] for a in chosen})!=len(m['nodes']):
            raise AssertionError('selected policy cardinality')
        policy={k:[self.rec[i]['id'] for i in ids] for k,s,ids,w,t in chosen}
        leaf={k:t[1] for k,s,ids,w,t in chosen if t is not None}
        min_r=min(F(t['reserve']) for t in leaf.values())
        if maximize_reserve and abs(float(min_r*scale)-result.x[-1])>1e-6:raise AssertionError('reserve objective mismatch')
        return {'status':'FEASIBLE','manifest':list(z),'policy':policy,'leaves':leaf,'reserve':str(min_r),
                'mass':sum(q*j['mass'] for q,j in zip(z,m['catalogue'])), 'cost':sum(q*j['cost'] for q,j in zip(z,m['catalogue'])),
                'gap':float(getattr(result,'mip_gap',0) or 0),**info}
    def optimize(self,**kwargs):
        # Outer exact finite catalogue enumeration, no feasibility table.
        out=[];unknown=0
        for z in sorted(catalogue(self.m),key=lambda z:sum(q*j['mass'] for q,j in zip(z,self.m['catalogue']))):
            mass=sum(q*j['mass'] for q,j in zip(z,self.m['catalogue']))
            if out and mass>out[0]['mass']:break
            a=self.solve(z,**kwargs)
            if a['status']=='FEASIBLE':out.append(a)
            elif a['status']=='UNKNOWN':unknown+=1
        if not out:return {'status':'UNKNOWN' if unknown else 'INFEASIBLE','unknown':unknown}
        best=min(out,key=lambda a:(a['mass'],a['cost'],-F(a['reserve']),a['manifest']))
        return {'status':'FEASIBLE_NOT_CERTIFIED_OPTIMAL' if unknown else 'FEASIBLE','best':best,'mass_optima':len(out),'unknown':unknown}
