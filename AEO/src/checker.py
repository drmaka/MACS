"""Independent recursive Boolean checker and exhaustive small-instance reference."""
from functools import lru_cache

def truth(c,mask):
    if mask<0 or mask>>c.n:raise ValueError("design out of range")
    @lru_cache(None)
    def visit(i):
        op,arg=c.gates[i]
        if op=="var":return (mask&(2**arg))!=0
        if op=="true":return True
        if op=="false":return False
        if op=="and":return not any(not visit(j) for j in arg)
        if op=="or":return not all(not visit(j) for j in arg)
        raise ValueError(op)
    return visit(c.root)

def exhaustive(c):
    best=None
    for y in range(2**c.n):
        cost=sum(c.weights[j] for j in range(c.n) if y&(1<<j))
        if best is not None and cost>=best[0]:continue
        if truth(c,y):best=(cost,y)
    return best
