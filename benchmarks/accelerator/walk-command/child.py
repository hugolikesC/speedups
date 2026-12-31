"""Run the installed package or the literal implementation in a new process."""
import json
import os
import sys


def run(mode,source,path):
    with open(path,"rb") as f:
        job=json.load(f)
    nxt,cost,queries=job
    args=tuple(nxt),tuple(cost),tuple(map(tuple,queries))
    if mode=="D":
        sys.path.insert(0,os.path.dirname(source))
        import workload
        return workload.direct(*args)
    if mode!="P":
        raise ValueError(mode)
    from speedups.accelerator import Accelerator
    return Accelerator().walk(*args)


if __name__=="__main__":
    print(json.dumps(run(*sys.argv[1:]),separators=(",",":")))
