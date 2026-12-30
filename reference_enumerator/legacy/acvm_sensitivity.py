from fractions import Fraction as F

def run(stock=120,demand=84,normal=80,degraded=40,repair=None,horizon=60):
    x,t=F(stock),F(0)
    assert x>=0 and min(demand,normal,degraded)>=0
    if x==0:return t
    for end,rate in [(F(repair),degraded),(F(horizon),normal)] if repair is not None else [(F(horizon),degraded)]:
        end=min(end,F(horizon)); dt=end-t; net=F(rate)-demand
        if net<0 and x+net*dt<=0:
            hit=x/(-net); assert x+net*hit==0
            return t+hit
        old=x;x+=net*dt;assert x-old==net*dt
        t=end
        if t==horizon:break
    return None

def fmt(x):return 'censored' if x is None else f'{float(x):.6f}'
if __name__=='__main__':
    for s in (0,60,120,180,240):print('reserve',s,fmt(run(stock=s)))
    for d in (70,84,100):print('demand',d,fmt(run(demand=d)))
    for p in (0,20,40,60,84,100):print('production',p,fmt(run(degraded=p)))
    for r in (0,1,2,3,4):print('repair',r,fmt(run(repair=r)))
    assert run()==F(30,11)
    assert run(repair=2)==10
    assert run(stock=0)==0
    assert run(degraded=84) is None
    assert run(degraded=100) is None
    assert run(degraded=0)==F(10,7)
    assert all(run(stock=s)<=run(stock=s+1) for s in range(1,240))
    print('All assertions passed; exact rational mass balance checked at every interval.')
