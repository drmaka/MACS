"""Exact rational inventory witness checker; not a full ACVM solver."""
from fractions import Fraction as F


def check(nodes, initial, capacity):
    """Nodes in topological order; observed event tree, two dependency tags."""
    def ledger(raw):
        if set(raw) != set(initial):
            raise ValueError('ledger keys')
        out = {k: F(v) for k, v in raw.items()}
        if any(v < 0 for v in out.values()):
            raise ValueError('negative quantity')
        return out
    def bounds(x):
        for i, cap in capacity.items():
            if x[i + ':E'] + x[i + ':L'] > F(cap):
                raise ValueError('capacity')
        if any(v < 0 for v in x.values()):
            raise ValueError('stock deficit')
    if not nodes or set(initial) != {i + ':' + t for i in capacity for t in ('E', 'L')}:
        raise ValueError('schema')
    start = ledger(initial)
    bounds(start)
    states, times = {}, {}
    for n in nodes:
        key, parent, time = n['id'], n['parent'], F(n['time'])
        if key in states or (parent is None and states) or (parent is not None and parent not in states):
            raise ValueError('tree')
        if (parent is None and time != 0) or (parent is not None and time <= times[parent]):
            raise ValueError('time')
        x = dict(start if parent is None else states[parent])
        for field, sign in [('arrival', 1), ('loss', -1), ('withdrawal', -1)]:
            for k, v in ledger(n[field]).items():
                x[k] += sign * v
            bounds(x)
        states[key], times[key] = x, time
    return states
