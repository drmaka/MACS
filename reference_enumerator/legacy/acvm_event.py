from fractions import Fraction as F

def run(initial=(120,200,60), power=False, controller=False, repair=None, horizon=60):
    x=list(map(F,initial)); t=F(0); cap=F(60)
    assert all(v>=0 for v in x) and x[2]<=cap
    while t<horizon:
        if min(x)==0:return t,tuple(i for i,v in enumerate(x) if v==0)
        fixed=repair is not None and t>=repair
        rates=list(map(F,(-44 if controller and not fixed else -4,-30 if controller and not fixed else -5,-20 if power and not fixed else 20)))
        if x[2]==cap and rates[2]>0:rates[2]=F(0)
        dt=F(horizon)-t
        if repair is not None and t<repair:dt=min(dt,F(repair)-t)
        for v,r in zip(x,rates):
            if r<0:dt=min(dt,-v/r)
        if rates[2]>0:dt=min(dt,(cap-x[2])/rates[2])
        old=x[:];x=[v+r*dt for v,r in zip(x,rates)]
        assert all(v>=0 for v in x) and x[2]<=cap
        assert all(v-u==r*dt for v,u,r in zip(x,old,rates))
        t+=dt
    return (t,tuple(i for i,v in enumerate(x) if v==0)) if min(x)==0 else (None,())

if __name__=='__main__':
    cases={'baseline':{},'power':{'power':True},'controller':{'controller':True},'common':{'power':True,'controller':True},'repair2':{'power':True,'controller':True,'repair':2},'repair3':{'power':True,'controller':True,'repair':3},'water limited':{'initial':(120,5,60)},'zero battery':{'initial':(120,200,0)},'simultaneous':{'initial':(132,200,60),'power':True,'controller':True},'censored':{'horizon':1}}
    for name,kw in cases.items():print(name,run(**kw))
    assert run(power=True)==(F(3),(2,))
    assert run(controller=True)==(F(30,11),(0,))
    assert run(power=True,controller=True,repair=2)==(F(10),(0,))
    assert run(initial=(132,200,60),power=True,controller=True)==(F(3),(0,2))
    assert run(initial=(120,5,60))==(F(1),(1,))
    for i in range(1,240):assert run(initial=(i,200,60),controller=True)[0]<=run(initial=(i+1,200,60),controller=True)[0]
    print('All assertions passed; exact net stock balances and battery bounds checked.')
