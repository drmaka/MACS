"""Deterministic synthetic benchmark functions; not official external datasets."""
import random
from aeo_cert import Circuit

def generate(family,n,seed):
    r=random.Random(seed); weights=[r.randint(1,15) for _ in range(n)]
    g=[("var",j) for j in range(n)]
    def gate(op,a):
        a=list(dict.fromkeys(a))
        if len(a)==1:return a[0]
        if not a:return const(op=="and")
        g.append((op,a));return len(g)-1
    def const(v):
        g.append(("true" if v else "false",None));return len(g)-1
    if family=="cover":
        root=gate("and",[gate("or",r.sample(range(n),min(n,r.randint(2,5)))) for _ in range(2*n)])
    elif family=="vertex":
        edges=[(i,j) for i in range(n) for j in range(i+1,n) if r.random()<min(.45,4/n)]
        root=gate("and",[gate("or",edge) for edge in edges])
    elif family=="complement":
        # Shared alternative recipes (OR), each requires multiple inputs (AND).
        clauses=[]
        for i in range(n//2):
            clauses.append(gate("or",[gate("and",r.sample(range(n),r.randint(2,3))) for _ in range(4)]))
        root=gate("and",clauses)
    elif family=="causal":
        # OR at each decision, AND over required capabilities and all possible next states.
        # Non-recombining tree of depth 3; each action has a distinct pair of possible successor states.
        def state(depth):
            if depth==0:
                return gate("or",r.sample(range(n),3))
            acts=[]
            for _ in range(2):
                acts.append(gate("and",r.sample(range(n),2)+[state(depth-1),state(depth-1)]))
            return gate("or",acts)
        root=state(3)
    elif family=="threshold":
        # k-out-of-n monotone threshold via dynamic programming circuit.
        k=n//3;prev=[const(True)]+[const(False)]*k
        for j in range(n):
            prev=[prev[0]]+[gate("or",[prev[i],gate("and",[j,prev[i-1]])]) for i in range(1,k+1)]
        root=prev[k]
    else:raise ValueError(family)
    return Circuit(n,g,root,weights)
