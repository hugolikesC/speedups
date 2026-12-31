"""Trusted child for a single repeated schedule from a prepared JSON document."""
import json
import os
import sys


def invoke(mode,folder,code,path):
    here=os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0,os.path.join(here,folder,code))
    import workload
    with open(path,"rb") as f:
        start,steps,ticks=json.load(f)
    state=tuple(start)
    schedule=tuple(tuple(tuple(r) for r in step) for step in steps)
    if mode=="D":
        return workload.direct(state,schedule,ticks)
    if mode=="X":
        sys.path.insert(0,os.path.join(here,"specialists",code))
        import specialist
        return specialist.advance(state,schedule,ticks)
    if mode in ("A","M"):
        from speedups.accelerator import Accelerator
        if mode=="M":
            return Accelerator(strategy="direct").advance(state,schedule,ticks)
        return Accelerator().advance(state,schedule,ticks)
    raise ValueError(mode)


if __name__=="__main__":
    print(json.dumps(invoke(*sys.argv[1:]),separators=(",",":")))
