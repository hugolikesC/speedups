"""One measurement using a trusted, fixed workload from this study."""
import json
import os
import sys


def run(method, name, path):
    if not name.isascii() or not name.isalpha() or not name.isupper() or len(name)>2:
        raise ValueError("expected a workload identifier")
    here=os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "loop", name))
    import workload
    with open(path,"rb") as f:
        params=json.load(f)
    if method=="D":
        return workload.direct(params)
    if method=="X":
        return workload.specialist(params)
    if method not in ("A","M"):
        raise ValueError(method)
    from speedups.accelerator import Accelerator
    engine=Accelerator(strategy="auto" if method=="A" else "direct")
    return engine.range_sum(workload.SOURCE,params)


if __name__=="__main__":
    print(run(*sys.argv[1:]))
