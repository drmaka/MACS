"""Strict schema for the bounded MACS graph model. No baseline imports."""
from itertools import product
from fractions import Fraction

class DataError(ValueError): pass

def require(ok,msg):
    if not ok: raise DataError(msg)
def integer(x,lo=0): return type(x) is int and x>=lo
def model_check(m):
    try:
        c=m['commodities']; n=len(c)
        require(isinstance(c,list) and n>0 and all(isinstance(x,str) and x for x in c) and len(set(c))==n,'commodities')
        require(len(m.get('units',[]))==n and all(isinstance(x,str) and x for x in m['units']),'units missing')
        def vec(v,lo=0):require(isinstance(v,list) and len(v)==n and all(integer(x,lo) for x in v),'vector')
        def ids(v,known,label):
            require(isinstance(v,list) and all(isinstance(x,str) and x in known for x in v) and len(v)==len(set(v)),label)
        def counts(x,known,label):
            require(isinstance(x,dict) and set(x)<=known and all(integer(v) for v in x.values()),label)
        for k in ('initial_local','initial_external','capacity','floor','terminal','replacement'):vec(m[k])
        vec(m['weights'],1)
        require(integer(m['horizon'],1) and integer(m['cutoff']),'time')
        require(all(m['floor'][i]<=m['capacity'][i] and m['terminal'][i]<=m['capacity'][i] and m['initial_local'][i]+m['initial_external'][i]<=m['capacity'][i] for i in range(n)),'stock bounds')
        require(any(m['replacement']),'positive replacement obligation required')
        require(set(m['budgets'])=={'mass','volume','cost'} and all(integer(v) for v in m['budgets'].values()),'budgets')
        known=set(m['assets']);counts(m['assets'],known,'assets')
        counts(m.get('terminal_assets',{}),known,'terminal assets')
        require(isinstance(m['workers'],dict) and all(isinstance(k,str) and isinstance(v,list) and all(isinstance(q,str) for q in v) for k,v in m['workers'].items()),'workers')
        skills={x for s in m['workers'].values() for x in s}
        rec=m['recipes']; cat=m['catalogue']
        require(isinstance(rec,list) and len({r['id'] for r in rec})==len(rec) and all(isinstance(r['id'],str) and r['id'] for r in rec),'recipe IDs')
        require(isinstance(cat,list) and len({j['id'] for j in cat})==len(cat) and all(isinstance(j['id'],str) and j['id'] for j in cat),'cargo IDs')
        for r in rec:
            vec(r['input']);vec(r['output']);counts(r['assets'],known,'recipe assets');counts(r['install'],known,'install')
            require(integer(r['duration'],1) and type(r['qa']) is bool,'lead time/QA')
            require(isinstance(r['skills'],list) and all(s in skills for s in r['skills']),'unknown skill')
        for j in cat:
            vec(j['stock']);counts(j['assets'],known,'cargo assets')
            require(integer(j['mass'],1) and all(integer(j[k]) for k in ('cost','volume','max','arrival')),'cargo quantities')
            require(j['arrival']<m['horizon'],'cargo arrival outside horizon')
        nodes=m['nodes'];stack=[(m['root'],0)];seen=set()
        while stack:
            k,t=stack.pop()
            require(k not in seen and k in nodes,'tree cycle, shared child or unknown node')
            seen.add(k); q=nodes[k]
            require(type(q['t']) is int and q['t']==t and t<m['horizon'],'node time')
            require(isinstance(q['children'],list) and bool(q['children'])==(t<m['horizon']-1),'horizon/tree')
            vec(q['supply']);vec(q['loss']);counts(q.get('asset_loss',{}),known,'asset loss')
            ids(q['disabled'],known,'disabled assets');ids(q['workers_lost'],m['workers'],'unknown worker')
            ids(q['qa_fail'],{r['id'] for r in rec},'unknown QA recipe')
            ids(q['blocked_cargo'],{j['id'] for j in cat},'unknown blocked cargo')
            require(isinstance(q['demand'],dict) and bool(q['demand']),'entitlements')
            for v in q['demand'].values():vec(v)
            for i,d in enumerate(m['replacement']):
                require(not d or (m['initial_local'][i]==0 and q['supply'][i]==0),'local replacement credit must originate in production')
            stack.extend((ch,t+1) for ch in q['children'])
        require(seen==set(nodes),'unreachable nodes')
        # Positive denominator on EVERY path, not just one node.
        stack=[(m['root'],0)]
        while stack:
            k,s=stack.pop();q=nodes[k];s+=sum(sum(v) for v in q['demand'].values())
            if q['children']: stack.extend((ch,s) for ch in q['children'])
            else:require(s>0,'zero service denominator on a path')
    except (KeyError,TypeError,AttributeError,IndexError) as e:raise DataError(str(e)) from e
    return m

def targets(rho,eps):
    require(isinstance(rho,(int,Fraction)) and not isinstance(rho,bool) and isinstance(eps,(int,Fraction)) and not isinstance(eps,bool) and 0<=rho<=1 and 0<=eps<=1,'exact targets in [0,1]')
def manifest_check(m,z):
    require(isinstance(z,(list,tuple)) and len(z)==len(m['catalogue']),'manifest length')
    require(all(integer(q) and q<=j['max'] for j,q in zip(m['catalogue'],z)),'manifest count')
    return all(sum(q*j[k] for q,j in zip(z,m['catalogue']))<=m['budgets'][k] for k in m['budgets'])
def catalogue(m):
    for z in product(*(range(j['max']+1) for j in m['catalogue'])):
        if manifest_check(m,z):yield z
