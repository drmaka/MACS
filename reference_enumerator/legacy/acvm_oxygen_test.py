"""Synthetic oxygen-stock verification; not habitat certification."""
from fractions import Fraction as F
def run(dt, repair=None, cargo=None, failure=True, staff_loss=False):
    t, stock = F(0), F(120)
    while t < 40:
        supply = 40 if failure and (repair is None or t < repair or staff_loss) else 80
        end = min(t+dt,F(40))
        for event in (repair,cargo):
            if event is not None and t < event < end: end=event
        if cargo is not None and t == cargo: stock += 60
        deficit=84-supply
        if stock <= deficit*(end-t): return t+stock/deficit
        stock -= deficit*(end-t)
        t=end
    return None
if __name__ == "__main__":
    cases=[("normal",dict(failure=False)),("failure",{}),("repair",dict(repair=F(2))),("late repair",dict(repair=F(3))),("delayed cargo",dict(cargo=F(3))),("early cargo",dict(cargo=F(2))),("staff loss",dict(repair=F(2),staff_loss=True))]
    for name,kw in cases:
        vals=[run(dt,**kw) for dt in (F(1),F(1,4),F(1,24))]
        assert len(set(vals))==1
        print(name, float(vals[0]))
