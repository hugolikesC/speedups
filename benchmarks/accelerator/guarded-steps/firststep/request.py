"""A fresh interpreter for exactly one requested answer."""
import sys
from time import perf_counter_ns

_,folder,path,kind,method,seed,n,file=sys.argv
sys.path.insert(0,folder)
seed=int(seed)
n=int(n)
with open(path,"rb") as stream:
    source=stream.read()
if kind=="bytes":
    with open(file,"rb") as stream:
        data=stream.read()
    params=(data,seed)
else:
    params=(seed,n)

if method=="extension":
    assert "firststep" not in sys.modules
    start=perf_counter_ns()
    import firststep
    loaded=perf_counter_ns()
    if kind=="step":
        result=firststep.step(source,seed,n)
    else:
        result=firststep.run(source,"solve",*params)
    end=perf_counter_ns()
else:
    ns={"__name__":"bench","__file__":path}
    exec(compile(source,path,"exec"),ns)
    if kind=="step":
        initial=ns["initial"]
        update=ns["step"]
        control=ns["control"]
        if method=="solve":
            def literal(seed,n):
                s=initial(seed)
                for _ in range(n):
                    s=update(*s)
                return s
            start=loaded=perf_counter_ns()
            result=literal(seed,n)
        else:
            start=loaded=perf_counter_ns()
            result=control(initial(seed),n)
    else:
        operation=ns[method]
        start=loaded=perf_counter_ns()
        result=operation(*params)
    end=perf_counter_ns()
print(loaded-start,end-loaded)
print(repr(result))
