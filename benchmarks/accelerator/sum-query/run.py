"""Child for the whole-command study. Accept trusted local benchmark inputs only."""
import json
import os
import sys


def run(method, folder, job, index):
    here = os.path.dirname(os.path.abspath(__file__))
    if folder=="control":
        sys.path.insert(0,here)
        import control as workload
    else:
        sys.path.insert(0,os.path.join(here,folder,job))
        import workload
    with open(index,"rb") as reader:
        data = {k:tuple(map(tuple,v)) for k,v in json.load(reader).items()}
    if method=="D":
        return workload.direct(data)
    if method=="A" or method=="U":
        from speedups.accelerator import Accelerator
        return Accelerator().sum_query(workload.SOURCE,data,check=method=="A")
    if method=="X":
        if folder=="corpus":
            return workload.specialist(data)
        sys.path.insert(0,os.path.join(here,"specialists",job))
        from specialist import solve
        return solve(data)
    raise ValueError(method)


if __name__=="__main__":
    print(run(*sys.argv[1:]))
