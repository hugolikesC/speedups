"""Independently interpret bounded test expressions at each point for small jobs."""
import ast
from collections import Counter
from operator import add,sub,mul,pow,floordiv,eq,ne,lt,le,gt,ge
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parents[2])]
from reader import read

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
FAMILIES = ("applications","transfer")
SEEDS = (2436001,9142043)
OPS = {ast.Add:add,ast.Sub:sub,ast.Mult:mul,ast.Pow:pow,ast.FloorDiv:floordiv,
       ast.Lt:lt,ast.LtE:le,ast.Eq:eq,ast.NotEq:ne,ast.Gt:gt,ast.GtE:ge}


def load(group,k):
    assert k in NAMES
    name = {"applications":"workload","transfer":"workload","cases":"cases","readers":"parser"}[group]
    return runpy.run_path(str(HERE/group/k/(name+".py")))


def point(t,values):
    if isinstance(t,ast.Constant):
        assert type(t.value) is int
        return t.value
    if isinstance(t,ast.Name):
        return values[t.id]
    if isinstance(t,ast.UnaryOp):
        assert isinstance(t.op,(ast.UAdd,ast.USub))
        v = point(t.operand,values)
        return v if isinstance(t.op,ast.UAdd) else -v
    if isinstance(t,ast.BinOp):
        right = point(t.right,values)
        if isinstance(t.op,ast.Pow):
            assert right in (2,3)
        return OPS[type(t.op)](point(t.left,values),right)
    if isinstance(t,ast.Compare):
        assert len(t.ops)==1
        return OPS[type(t.ops[0])](point(t.left,values),point(t.comparators[0],values))
    if isinstance(t,ast.BoolOp):
        assert isinstance(t.op,ast.And)
        return all(point(v,values) for v in t.values)
    if isinstance(t,ast.IfExp):
        return point(t.body if point(t.test,values) else t.orelse,values)
    raise AssertionError(type(t))


def direct(source,params):
    gen = ast.parse(source,mode="eval").body.args[0]
    assert isinstance(gen,ast.GeneratorExp)
    values = params.copy()
    h = params["h"] if len(gen.generators)==2 else 1
    assert params["n"] <= 2000 and h <= 2000
    total = 0
    for x in range(params["n"]):
        values["x"] = x
        for y in range(h):
            values["y"] = y
            if all(point(t,values) for g in gen.generators for t in g.ifs):
                total += point(gen.elt,values)
    return total


def checked(request):
    kind,args = request
    if kind == "rounded":
        from speedups._rounded_check import oracle
    elif kind == "rate":
        from speedups._piecewise_check import oracle
    elif kind == "paired":
        from speedups._paired_check import oracle
    else:
        assert kind == "grid"
        from speedups._grid_check import oracle
    return oracle(*args)


def known():
    for k in NAMES:
        cases = load("cases",k)["cases"]()
        assert type(cases) is tuple and len(cases) == 6
        for i,(label,source,params,want) in enumerate(cases):
            assert type(label) is str and type(want) is int
            yield (k,i),source,params,want


def sample(group):
    for i,k in enumerate(NAMES):
        app = load(group,k)
        for j,(n,h) in enumerate(((0,0),(0,16),(15,0),(1,1),(2,7),(5,3),
                                  (13,13),(29,35),(71,24),(103,73),(10**15,10**15-37))):
            seed = i+7951*j
            source,params = app["generate"](seed,n,h)
            assert params["n"]==n and ("h" not in params or params["h"]==h)
            assert (source,params)==app["generate"](seed,n,h)
            yield (k,j),source,params,app["direct"]


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    for group in FAMILIES:
        kinds = Counter()
        for label,source,params,loop in sample(group):
            request = read(source,params)
            want = checked(request)
            if params["n"] <= 2000:
                assert direct(source,params)==loop(params)==want, (group,label,source,params,want)
            kinds[request[0]] += 1
        assert sorted(kinds.values()) == [66]*4
        print(group,dict(kinds))
    kinds = Counter()
    for label,source,params,want in known():
        request=read(source,params)
        assert checked(request)==want,(label,source,params,want)
        if max(params["n"],params.get("h",0)) <= 150:
            assert direct(source,params)==want
        kinds[request[0]] += 1
    assert sorted(kinds.values())==[36]*4
    print("Known examples",dict(kinds))


if __name__ == "__main__":
    check()
