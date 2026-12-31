"""One invocation on trusted benchmark files only."""
import json
import os
import sys


def run(method,source,path):
    if method=="P":
        from speedups.accelerator import Accelerator
    else:
        # Only the controller supplies these trusted local module paths.
        sys.path.insert(0,os.path.dirname(source))
        if os.path.basename(source)=="control.py":
            import control as workload
        else:
            import workload
    with open(path,"rb") as f:
        tables={k:tuple(map(tuple,rows)) for k,rows in json.load(f).items()}
    if method=="P":
        return Accelerator().sum_query(source,tables)
    if method=="D":
        return workload.direct(tables)
    raise ValueError(method)


if __name__=="__main__":
    print(run(*sys.argv[1:]))
