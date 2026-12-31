"""One new Python process for an application-specific control."""
import json
import os
import sys


def main(kind,path,data):
    sys.path.insert(0,os.path.dirname(path))
    import specialist
    with open(data,"rb") as f:
        raw=json.load(f)
    if kind=="sum":
        return specialist.solve({k:tuple(map(tuple,rows)) for k,rows in raw.items()})
    if kind=="ranges":
        return specialist.solve(raw)
    a,b,c=raw
    if kind=="step":
        return specialist.solve(tuple(a),tuple(tuple(map(tuple,m)) for m in b),c)
    if kind=="walk":
        return specialist.solve(tuple(a),tuple(b),tuple(map(tuple,c)))
    raise ValueError(kind)


if __name__=="__main__":
    print(json.dumps(main(*sys.argv[1:]),separators=(",",":")))
