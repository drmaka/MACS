"""Exact cargo and information-set witness validation."""
from fractions import Fraction
import json

def q(x):
    if isinstance(x, (bool,float)): raise ValueError('use exact rational quantities')
    y=Fraction(x)
    if y<0: raise ValueError('negative quantity')
    return y

def count(x):
    if type(x) is not int or x<0: raise ValueError('integer count required')
    return x

def check_cargo(items, manifest, limits, cutoff, nodes):
    if set(items)!=set(manifest) or set(limits)!={'mass','volume','cost'}: raise ValueError('schema')
    cutoff=q(cutoff)
    for j in items:
        count(manifest[j])
        if q(items[j]['mass'])<=0: raise ValueError('mass must be positive')
    for r in limits:
        if sum(q(items[j][r])*manifest[j] for j in items)>q(limits[r]): raise ValueError(r+' limit')
    states={}; histories={}; actions={}
    if not nodes: raise ValueError('empty tree')
    for n in nodes:
        k,p,t=n['id'],n['parent'],q(n['time'])
        if k in states or (p is None and (states or t!=0)) or (p is not None and (p not in states or t<=states[p][0])): raise ValueError('tree')
        delivered=dict(manifest) if p is None else states[p][1].copy()
        for j,v in n['delivery'].items():
            if j not in items: raise ValueError('unknown cargo')
            count(v)
            if v and t>cutoff: raise ValueError('cutoff')
            delivered[j]-=v
            if delivered[j]<0: raise ValueError('duplicate delivery')
        # Observations must be canonical, complete exogenous observations supplied by instance.
        obs=json.dumps(n['observation'],sort_keys=True,allow_nan=False)
        h=(() if p is None else histories[p])+((t,obs),)
        action=json.dumps(n['action'],sort_keys=True,allow_nan=False)
        if h in actions and actions[h]!=action: raise ValueError('nonanticipativity')
        actions[h]=action; histories[k]=h; states[k]=(t,delivered)
    return states
