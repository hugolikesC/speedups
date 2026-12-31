"""Run the installed package or the literal implementation in a new process."""
import json
import os
import sys


def run(mode,source,path):
    with open(path,"rb") as f:
        job=json.load(f)
    state,schedule,ticks=job
    args=tuple(state),tuple(tuple(map(tuple,s)) for s in schedule),ticks
    if mode=="D":
        sys.path.insert(0,os.path.dirname(source))
        import workload
        return workload.direct(*args)
    if mode!="P":
        raise ValueError(mode)
    from speedups.accelerator import Accelerator
    return Accelerator().advance(*args)


if __name__=="__main__":
    print(json.dumps(run(*sys.argv[1:]),separators=(",",":")))
