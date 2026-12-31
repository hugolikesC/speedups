"""Two independent checks for a deterministic workflow with a running total."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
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


def validate(nxt,cost,queries):
    n=len(nxt)
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert 1<=n<=200000 and len(cost)==n and len(queries)<=200000
    assert all(type(j) is int and 0<=j<n for j in nxt)
    assert all(type(v) is int and -1000000<=v<=1000000 for v in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair)==2
        x,t=pair
        assert type(x) is type(t) is int and 0<=x<n and 0<=t<=10**15


def typed(answer):
    return type(answer) is tuple and all(type(p) is tuple and len(p)==2 and
        type(p[0]) is type(p[1]) is int for p in answer)


def orbit(nxt,cost,queries):
    """Use first occurrences and prefix differences, separately for each start."""
    answers=[]
    for x,t in queries:
        seen={}
        path=[]
        sums=[0]
        while len(path)<t and x not in seen:
            seen[x]=len(path)
            path.append(x)
            sums.append(sums[-1]+cost[x])
            x=nxt[x]
        if len(path)==t:
            answers.append((x,sums[-1]))
        else:
            a=seen[x]
            q,r=divmod(t-a,len(path)-a)
            answers.append((path[a+r],sums[a+r]+q*(sums[-1]-sums[a])))
    return tuple(answers)


def oracle(nxt,cost,queries):
    """Square transitions and their sums one level at a time."""
    places=[x for x,_ in queries]
    sums=[0]*len(queries)
    steps=[t for _,t in queries]
    power=1
    maximum=max(steps,default=0)
    while power<=maximum:
        for i,t in enumerate(steps):
            if power&t:
                x=places[i]
                sums[i]+=cost[x]
                places[i]=nxt[x]
        power*=2
        if power<=maximum:
            cost=[a+cost[j] for a,j in zip(cost,nxt)]
            nxt=[nxt[j] for j in nxt]
    return tuple(zip(places,sums))


def second(args,answer):
    nxt,cost,queries=args
    if len(nxt)*len(queries)<=1200000:
        return orbit(*args)==answer
    # Keep this check linear in the state count on large batches.
    q=list(range(0,len(queries),max(1,len(queries)//16)))
    return orbit(nxt,cost,tuple(queries[i] for i in q))==tuple(answer[i] for i in q)
