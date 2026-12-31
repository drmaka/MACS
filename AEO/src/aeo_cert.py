"""Finite monotone circuit design; exact MILP-backed cut search (solver status qualified)."""
from dataclasses import dataclass
from time import perf_counter
from itertools import product
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_array

@dataclass
class Circuit:
    n:int
    gates:list
    root:int
    weights:list
    def __post_init__(self):
        if self.n!=len(self.weights) or any(not isinstance(w,int) or w<=0 for w in self.weights):
            raise ValueError("positive integer weights required")
        if not (0<=self.root<len(self.gates)) or len(self.gates)<self.n:
            raise ValueError("invalid root")
        for i,(op,a) in enumerate(self.gates):
            if i<self.n:
                if op!="var" or a!=i: raise ValueError("invalid variable")
            elif op in ("and","or"):
                if not a or any(not isinstance(k,int) or k<0 or k>=i for k in a): raise ValueError("non-topological gate")
            elif op not in ("true","false"): raise ValueError("invalid gate")
    def values(self,mask):
        v=[]
        for op,a in self.gates:
            if op=="var": x=bool(mask>>a&1)
            elif op=="and": x=all(v[k] for k in a)
            elif op=="or": x=any(v[k] for k in a)
            else: x=op=="true"
            v.append(x)
        return v
    def cost(self,mask):return sum(w for i,w in enumerate(self.weights) if mask>>i&1)
    @property
    def full(self):return (1<<self.n)-1

def reduce_masks(masks,k):
    out=[]
    for b in sorted(set(masks),key=lambda x:(x.bit_count(),x)):
        if not any(a&b==a for a in out):
            out.append(b)
            if len(out)==k:break
    return out

def certs(c,mask,k):
    if k<1:raise ValueError("k>=1")
    v=c.values(mask)
    f=[]
    for i,(op,a) in enumerate(c.gates):
        if v[i]:q=[]
        elif op=="var":q=[1<<a]
        elif op=="false":q=[0]
        elif op=="and":
            q=[]
            for j in a:
                if not v[j]:q=reduce_masks(q+f[j],k)
        else:
            q=[0]
            for j in a:q=reduce_masks((x|z for x in q for z in f[j]),k)
        f.append(q)
    return f[c.root]

def check_cut(c,b,mask):
    # Independent recursive evaluation, not using the propagation code.
    from checker import truth
    return b>=0 and b&~c.full==0 and b&mask==0 and not truth(c,c.full^b)

def solve_milp(weights,rows,deadline):
    # rows: (list of (column, coefficient), lower, upper)
    n=len(weights)
    left=deadline-perf_counter()
    if left<=0:return "timeout",None,None
    if not rows:return "optimal",0,0
    ri=[];ci=[];data=[];lb=[];ub=[]
    for k,(terms,l,u) in enumerate(rows):
        lb.append(l);ub.append(u)
        for i,v in terms:ri.append(k);ci.append(i);data.append(v)
    A=coo_array((np.asarray(data,dtype=float),(np.asarray(ri,dtype=np.int32),np.asarray(ci,dtype=np.int32))),shape=(len(rows),n)).tocsc()
    res=milp(np.asarray(weights,dtype=float),integrality=np.ones(n),bounds=Bounds(0,1),constraints=LinearConstraint(A,lb,ub),options={"time_limit":max(0.001,left),"mip_rel_gap":0.0})
    if res.status==2:return "infeasible",None,None
    if res.status!=0 or res.x is None:return "timeout_or_other",None,getattr(res,"mip_dual_bound",None)
    rounded=np.rint(res.x)
    if np.max(np.abs(res.x-rounded))>1e-5:raise RuntimeError("not binary")
    mask=sum((int(v)<<i) for i,v in enumerate(rounded))
    for terms,l,u in rows:
        z=sum(v*((mask>>i)&1) for i,v in terms)
        if not l<=z<=u:raise RuntimeError("master row violation")
    return "optimal",mask,int(sum(w*((mask>>i)&1) for i,w in enumerate(weights)))

def search(c,method,limit=2.0,max_calls=200,k=8):
    begin=perf_counter();deadline=begin+limit
    cuts=[];allcuts=[];calls=0;verify=0;master=0;lb=0;candidate=None
    def done(status,design=None):
        return dict(status=status,design=design,objective=c.cost(design) if design is not None else None,lower_bound=lb,calls=calls,cut_checks=verify,master_calls=master,cuts=len(cuts),generated_cuts=len(allcuts),seconds=perf_counter()-begin,cut_ledger=allcuts)
    while calls<max_calls and perf_counter()<deadline:
        if 0 in cuts:return done("infeasible")
        master+=1
        rows=[([(i,1) for i in range(c.n) if b>>i&1],1,np.inf) for b in cuts]
        st,candidate,bound=solve_milp(c.weights,rows,deadline)
        if st!="optimal":return done(st)
        lb=bound
        calls+=1
        if c.values(candidate)[c.root]:
            from checker import truth
            if not truth(c,candidate):raise RuntimeError("independent check rejected")
            return done("optimal",candidate)
        if method=="downset":new=[c.full^candidate]
        elif method=="grow":
            z=candidate
            for i in range(c.n):
                if z>>i&1:continue
                if calls>=max_calls or perf_counter()>=deadline:break
                calls+=1
                if not c.values(z|(1<<i))[c.root]:z|=1<<i
            new=[c.full^z]
        elif method in ("single","batch"):
            new=certs(c,candidate,1 if method=="single" else k)
        else:raise ValueError(method)
        if not new:raise RuntimeError("missing failure certificate")
        for b in new:
            verify+=1
            if not check_cut(c,b,candidate):raise RuntimeError("invalid cut")
            allcuts.append([candidate,b])
        cuts=reduce_masks(cuts+new,len(cuts)+len(new))
    return done("limit")

def direct(c,limit=2.0):
    begin=perf_counter()
    rows=[]
    for i,(op,a) in enumerate(c.gates):
        if op=="and":
            for j in a:rows.append(([(i,1),(j,-1)],-np.inf,0))
            rows.append(([(i,1)]+[(j,-1) for j in a],1-len(a),np.inf))
        elif op=="or":
            for j in a:rows.append(([(i,1),(j,-1)],0,np.inf))
            rows.append(([(i,1)]+[(j,-1) for j in a],-np.inf,0))
        elif op in ("true","false"):
            v=int(op=="true");rows.append(([(i,1)],v,v))
    rows.append(([(c.root,1)],1,1))
    st,mask,bound=solve_milp(c.weights+[0]*(len(c.gates)-c.n),rows,begin+limit)
    design=None if mask is None else mask&c.full
    if design is not None:
        from checker import truth
        assert truth(c,design)
    return dict(status=st,design=design,objective=c.cost(design) if design is not None else None,lower_bound=bound,calls=0,cut_checks=0,master_calls=1,cuts=0,generated_cuts=0,seconds=perf_counter()-begin,cut_ledger=[])
