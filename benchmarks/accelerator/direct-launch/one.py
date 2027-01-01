"""One answer from either command path or the FirstStep module itself."""
from time import perf_counter_ns
import sys

_,tools,method,engine,*args=sys.argv
sys.path.insert(0,tools)
assert not any(k in sys.modules for k in ("subprocess","direct_launch","firststep"))
start=perf_counter_ns()
if method=="module":
    import firststep
    with open(args[1],"rb") as src:
        code=src.read()
    if args[0]=="bytes":
        with open(args[3],"rb") as f:
            data=f.read()
        value=firststep.run(code,args[2],data,int(args[4]))
    elif args[0]=="range":
        value=firststep.run(code,args[2],int(args[3]),int(args[4]))
    else:
        assert args[0]=="step"
        value=firststep.step(code,int(args[2]),int(args[3]))
    out=(repr(value)+"\n").encode("ascii")
elif method=="direct":
    import direct_launch
    code,out,err=direct_launch.run([engine,*args])
    assert code==0 and not err
elif method=="standard":
    import subprocess
    result=subprocess.run([engine,*args],stdin=subprocess.DEVNULL,capture_output=True)
    assert result.returncode==0 and not result.stderr
    out=result.stdout
else:
    raise ValueError(method)
elapsed=perf_counter_ns()-start
sys.stdout.buffer.write(str(elapsed).encode("ascii")+b"\n"+out)
