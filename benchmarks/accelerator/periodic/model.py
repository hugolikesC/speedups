"""Independent generic references for recurring simultaneous integer updates."""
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


def validate(state,schedule,ticks):
    d=len(state)
    assert type(state) is tuple and 1<=d<=16 and type(ticks) is int and 0<=ticks<=10**15
    assert type(schedule) is tuple and 1<=len(schedule)<=16
    assert all(type(v) is int and abs(v)<=1000000 for v in state)
    for step in schedule:
        assert type(step) is tuple and len(step)==d
        for row in step:
            assert type(row) is tuple and len(row)==d+1
            assert all(type(v) is int and abs(v)<=1000000 for v in row)


def typed(state,answer):
    assert type(answer) is tuple and len(answer)==len(state)
    assert all(type(v) is int for v in answer)


def direct(state,schedule,ticks):
    for i in range(ticks):
        step=schedule[i%len(schedule)]
        state=tuple(row[-1]+sum(a*x for a,x in zip(row,state)) for row in step)
    return state


def product(a,b):
    """Plain dense matrix multiplication with a guard on the sizes of intermediates."""
    cols=list(zip(*b))
    result=tuple(tuple(sum(u*v for u,v in zip(row,col)) for col in cols) for row in a)
    if any(x.bit_length()>4096 for row in result for x in row):
        raise OverflowError("outside the bounded study domain")
    return result


def oracle(state,schedule,ticks):
    """Translate by adding a constant coordinate. Square complete periods only."""
    d=len(state)
    row=(0,)*d+(1,)
    periods,tail=divmod(ticks,len(schedule))
    out=tuple((x,) for x in (*state,1))
    if periods:
        operator=tuple(tuple(int(i==j) for j in range(d+1)) for i in range(d+1))
        for step in schedule:
            operator=product(step+(row,),operator)
        while periods:
            if periods&1:
                out=product(operator,out)
            periods>>=1
            if periods:
                operator=product(operator,operator)
    for step in schedule[:tail]:
        out=product(step+(row,),out)
    assert out[-1]==(1,)
    return tuple(r[0] for r in out[:-1])
