"""Small synthetic durations. Each row is a simultaneous register update."""

from math import comb
from pathlib import Path
import json

if __package__:
    from .kernel import PythonClock,block
else:
    from kernel import PythonClock,block


ROWS = {
    "count": block(shift=(1,0,1,1),length={"":1},moment_length={"":1},
                   time_moment={"":1},time_length={"":2},time={"":3}),
    "carry": block(shift=(0,1,2,1),length={"":2},moment_length={"":1},
                   moment={"V":1,"B":2},time_moment={"":4},time_length={"":1,"V":1},
                   time={"VV":1,"B":3,"":1}),
    "meter": block(shift=(1,1,3,2),length={"":1,"A":1},moment_length={"V":1},
                   moment={"AB":1,"BB":1,"":2},time_moment={"A":1,"":1},
                   time_length={"AV":1,"":2},time={"AAB":2,"VVV":1,"AN":3,"NV":1,"":5}),
}


def period(clock,names):
    """Compile a short schedule into one reusable transformation."""
    action = clock.identity
    for name in names:
        action = clock.compose(action,clock.compile(ROWS[name]))
    return action


def scalar(name,state,mask):
    """Separate register formulas used as a small reference interpreter."""
    a,b,v,n,l,m,t = state
    if name=="count":
        out = a,b,v+1,n+1,l+1,m+l,t+m+2*l+3
    elif name=="carry":
        out = b,a+b,v+2,n+1,l+2,m+l+v+2*b,t+4*m+(1+v)*l+v*v+3*b+1
    elif name=="meter":
        out = (a+b,a+2*b,v+3,n+2,l+a+1,m+v*l+a*b+b*b+2,
               t+(a+1)*m+(a*v+2)*l+2*a*a*b+v**3+3*a*n+n*v+5)
    else:
        raise ValueError(name)
    return tuple(x&mask for x in out)


def oracle(names,state,count,bits):
    """Direct short runs and a binomial identity for the long counter."""
    mask = (1<<bits)-1
    state = tuple(x&mask for x in state)
    if tuple(names)==("count",):
        a,b,v,n,l,m,t = state
        pairs = comb(count,2)
        out = (a,b,v+count,n+count,l+count,m+count*l+pairs,
               t+count*(m+2*l+3)+(l+2)*pairs+comb(count,3))
        return tuple(x&mask for x in out)
    for _ in range(count):
        for name in names:
            state = scalar(name,state,mask)
    return state


def fixtures():
    path = Path(__file__).with_name("fixtures.json")
    for case in json.loads(path.read_text(encoding="utf-8")):
        count = case["count"]
        if "power" in case:
            count += 1<<case["power"]
        yield case["name"],case["bits"],case["rows"],tuple(case["state"]),count,tuple(case["expected"])


if __name__=="__main__":
    for name,bits,rows,state,count,expected in fixtures():
        clock = PythonClock(bits)
        result = clock.plan(period(clock,rows)).apply(state,count)
        if result!=expected or result!=oracle(rows,state,count,bits):
            raise ArithmeticError(name)
        print(f"{name}   {bits} bits   T = {result[-1]}")
