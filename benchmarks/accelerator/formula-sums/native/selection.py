"""Check that the arithmetic in Packet uses the planned first-pass choices."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure as bench
TARGET=HERE.parents[1]/"first-command"/"formula"
BIND={"poly":"parseArithmetic","rate":"prices","split":"parseSum"}


def sums(data):
    rows=list(data.values())
    return {key:sum(row[key] for row in rows) for key in rows[0]}


def ranking(data):
    cost=sums(data)
    return sorted(cost,key=lambda k:(cost[k],bench.NAMES.index(k)))


def selected(key,rows=None):
    if rows is None:
        rows=bench.corpus(key)
    _,first=bench.replay(key,rows,1)
    return ranking(first["applications"])[0]


def code(key,chosen):
    name=bench.SECTIONS[key][0]
    source=HERE/name/f"{key}_{chosen}.go"
    body=source.read_text()
    before="func "+key+chosen+"("
    assert body.count(before)==1 and body.count("package main")==1
    body=body.replace("package main","package formula").replace(before,"func "+BIND[key]+"(")
    return f"// First-pass selection from formula-sums/native/{name}/{source.name}.\n"+body


def verify(write=False):
    for key in BIND:
        chosen=selected(key)
        wanted=code(key,chosen)
        dest=TARGET/(key+".go")
        if write:
            dest.write_text(wanted)
        assert dest.read_text()==wanted,dest
        print("Checked",dest.name,chosen,flush=True)


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in (["write"],["verify"]):
        raise SystemExit("use write or verify with assertions enabled")
    verify(sys.argv[1]=="write")
