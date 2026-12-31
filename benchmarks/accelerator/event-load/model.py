"""Independent controls for the duration of each signed load."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from collections import Counter, defaultdict
from itertools import accumulate
import sys

HERE=Path(__file__).resolve().parent
NAMES=["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]


def load(folder,name):
    files={"python":"candidate","applications":"workload","new":"workload",
           "challenges":"stress","specialists":"specialist"}
    if name not in NAMES:
        raise ValueError(name)
    path=HERE/folder/name/(files[folder]+".py")
    spec=spec_from_file_location(folder+"_"+name,path)
    m=module_from_spec(spec)
    sys.modules[spec.name]=m
    spec.loader.exec_module(m)
    return m


def validate(horizon,events):
    assert type(horizon) is int and 0<=horizon<=10**15
    assert type(events) is tuple and len(events)<=200000
    for e in events:
        assert type(e) is tuple and len(e)==3 and all(type(v) is int for v in e)
        a,b,w=e
        assert 0<=a<=b<=horizon and -10**6<=w<=10**6


def exact(out,horizon,events):
    assert type(out) is tuple
    assert all(type(v) is tuple and len(v)==2 and all(type(x) is int for x in v)
               and v[1]>0 for v in out)
    assert all(v[0]<w[0] for v,w in zip(out,out[1:]))
    assert sum(n for k,n in out)==horizon
    assert sum(k*n for k,n in out)==sum((b-a)*w for a,b,w in events)


def oracle(horizon,events):
    """Sort all signed endpoints and group the elapsed time by level."""
    delta=[(a,w) for a,b,w in events]
    delta.extend((b,-w) for a,b,w in events)
    delta.sort()
    last=level=0
    counts=defaultdict(int)
    for t,change in delta:
        if last<t:
            counts[level]+=t-last
        level+=change
        last=t
    if last<horizon:
        counts[level]+=horizon-last
    return tuple(sorted(counts.items()))


def second(horizon,events):
    """Consolidate simultaneous changes before visiting the distinct boundaries."""
    d=defaultdict(int)
    for a,b,w in events:
        d[a]+=w
        d[b]-=w
    d[horizon]+=0
    out=Counter()
    t=level=0
    for stop in sorted(d):
        if stop!=t:
            out[level]+=stop-t
        t=stop
        level+=d[stop]
    return tuple(sorted(out.items()))


def dense(horizon,events):
    if horizon>2000000:
        raise ValueError("dense control only for small horizons")
    d=[0]*(horizon+1)
    for a,b,w in events:
        d[a]+=w
        d[b]-=w
    d.pop()
    return tuple(sorted(Counter(accumulate(d)).items()))
