"""One complete invocation of a Python batch method on trusted files."""
import json
import os
import sys


def read(kind,expr,values):
    if kind=="sum":
        values={k:tuple(map(tuple,rows)) for k,rows in values.items()}
    elif kind=="step":
        a,b,c=values
        values=tuple(a),tuple(tuple(map(tuple,rows)) for rows in b),c
    elif kind=="walk":
        a,b,c=values
        values=tuple(a),tuple(b),tuple(map(tuple,c))
    elif kind!="ranges":
        raise ValueError(kind)
    return kind,expr,values


def calculate(engine,kind,expr,payload):
    if kind=="sum":
        return engine.sum_query(expr,payload)
    if kind=="ranges":
        return engine.range_sum(expr,payload)
    if kind=="walk":
        return engine.walk(*payload)
    if kind=="step":
        return engine.advance(*payload)
    raise ValueError(kind)


def main(method,path,file):
    with open(file,"rb") as src:
        jobs=tuple(read(*json.loads(line)) for line in src)
    if method=="P":
        from speedups.accelerator import Accelerator
        runner=Accelerator()
        results=tuple(calculate(runner,*job) for job in jobs)
    else:
        sys.path.insert(0,os.path.dirname(path))
        if method=="D":
            import workload
            results=tuple(workload.direct(*job) for job in jobs)
        elif method=="X":
            import specialist
            results=specialist.solve(jobs)
        else:
            raise ValueError(method)
    sys.stdout.write("".join(json.dumps(v,separators=(",",":"))+"\n" for v in results))


if __name__=="__main__":
    main(*sys.argv[1:])
