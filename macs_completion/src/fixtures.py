"""Independent small constructed instances; all units arbitrary."""
from copy import deepcopy
def node(t,children,n,demand,supply=None):
    return dict(t=t,children=children,supply=supply if supply is not None else [0]*n,loss=[0]*n,asset_loss={},disabled=[],workers_lost=[],qa_fail=[],blocked_cargo=[],demand={'resident':demand})
def recipe(id,inp,out,assets=None,duration=1,skills=None,install=None):
    return dict(id=id,input=inp,output=out,assets=assets or {},duration=duration,skills=skills or [],qa=True,install=install or {})
def cargo(id,n,mass,assets=None,stock=None,arrival=0):
    return dict(id=id,mass=mass,cost=mass,volume=mass,max=1,arrival=arrival,stock=stock or [0]*n,assets=assets or {})
def setup(c,nodes,h,recipes,assets,catalogue,local,external,replacement,root='r'):
    n=len(c)
    return dict(title='Constructed exact synthetic fixture',commodities=c,units=['toy unit']*n,
        initial_local=local,initial_external=external,capacity=[10]*n,floor=[0]*n,terminal=[0]*n,weights=[1]*n,
        assets=assets,workers={},recipes=recipes,catalogue=catalogue,nodes=nodes,horizon=h,root=root,replacement=replacement,cutoff=0,
        budgets={'mass':20,'volume':20,'cost':20})
def separate():
    # One machine can locally produce either food or qualified replacement. An
    # imported extra durable machine makes both possible; imported food is a seed.
    n=2;nodes={'r':node(0,['l'],n,[0,0]),'l':node(1,[],n,[1,0])}
    rs=[recipe('food',[0,0],[1,0],{'machine':1}),recipe('part',[0,0],[0,1],{'machine':1})]
    return setup(['food','part'],nodes,2,rs,{'machine':1},[cargo('machine',n,2,{'machine':1})],[0,0],[1,0],[0,1])
def clairvoyance():
    n=3;nodes={'r':node(0,['a','b'],n,[0,0,0]),'a':node(1,[],n,[1,0,0]),'b':node(1,[],n,[0,1,0])}
    rs=[recipe('make-a',[0]*n,[1,0,0],{'machine':1}),recipe('make-b',[0]*n,[0,1,0],{'machine':1}),recipe('part',[0]*n,[0,0,1])]
    return setup(['a','b','part'],nodes,2,rs,{'machine':1},[cargo('machine',n,2,{'machine':1})],[0]*n,[0]*n,[0,0,1])
def one_path(m,leaf):
    m=deepcopy(m);keep={leaf};k=leaf
    while k!=m['root']:
        k=next(p for p,v in m['nodes'].items() if k in v['children']);keep.add(k)
    m['nodes']={k:v for k,v in m['nodes'].items() if k in keep}
    for v in m['nodes'].values():v['children']=[c for c in v['children'] if c in keep]
    return m
def strict_capacity():
    m=separate();m['capacity']=[1,10];m['initial_local']=[1,0];m['initial_external']=[0,0]
    m['catalogue']=[cargo('extra food',2,1,stock=[1,0])]
    return m
def long_case(T):
    # Local renewable supply exactly covers service; one local non-renewable feed
    # can be used once to manufacture a qualified replacement. Tool purchased
    # once at day 0. At most one job ever starts; no independent physical claim.
    n=3;nodes={}
    for t in range(T):
        k='d'+str(t);nodes[k]=node(t,['d'+str(t+1)] if t<T-1 else [],n,[1,0,0],[1,0,0])
    m=setup(['service','feed','replacement'],nodes,T,[recipe('qualified-part',[0,1,0],[0,0,1],{'tool':1})],
            {'tool':0},[cargo('tool',n,1,{'tool':1})],[0,1,0],[0]*n,[0,0,1],root='d0')
    m['terminal_assets']={'tool':1};return m
