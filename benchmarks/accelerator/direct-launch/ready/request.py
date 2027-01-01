"""Import subprocess in both fresh parents before starting either clock."""
import subprocess
from time import perf_counter_ns
import sys

_,folder,method,*argv=sys.argv
sys.path.insert(0,folder)
assert "direct_launch" not in sys.modules and "subprocess" in sys.modules
if method=="standard":
    start=perf_counter_ns()
    import subprocess
    loaded=perf_counter_ns()
    result=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True)
    code,out,err=result.returncode,result.stdout,result.stderr
    end=perf_counter_ns()
elif method=="native":
    start=perf_counter_ns()
    import direct_launch
    loaded=perf_counter_ns()
    code,out,err=direct_launch.run(argv)
    end=perf_counter_ns()
else:
    raise ValueError(method)

sys.stdout.buffer.write(f"{loaded-start} {end-loaded} {code} {len(out)} {len(err)}\n".encode("ascii"))
sys.stdout.buffer.write(out)
sys.stdout.buffer.write(err)
