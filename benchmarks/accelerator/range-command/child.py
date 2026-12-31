"""Run the installed package or the literal implementation in a new process."""
import json
import os
import sys


def run(mode,source,path):
    with open(path,"rb") as f:
        job=json.load(f)
    if mode=="D":
        sys.path.insert(0,os.path.dirname(source))
        import workload
        return workload.direct(job)
    if mode!="P":
        raise ValueError(mode)
    from speedups.accelerator import Accelerator
    return Accelerator().range_sum(source,job)


if __name__=="__main__":
    print(json.dumps(run(*sys.argv[1:]),separators=(",",":")))
