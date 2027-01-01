"""Stress the strongest observed pair with controlled additional disruptions."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial as m

COUNTS=(0,1,4,8,16,24,28,32,40,48,64,80,96,112,128,256)


def collect(module):
    m.verify_sources()
    rows={}
    for turn in (1,2):
        stream=m.inputs(turn)["p3"]
        seed=next(seed for k,n,seed,_ in m.plan(turn) if (k,n)==("n3","p3"))
        for count in COUNTS:
            data=bytearray(stream)
            for j in range(count):
                data[(2*j+1)*len(data)//(2*count)]^=128
            raw=bytes(data)
            assert sum(a!=b for a,b in zip(stream,raw))==count
            value=m.reference("n3","p3",seed,raw)
            route,work=m.diagnostic(module,"n3","p3",seed,raw,value)
            assert route in (3,62,63)
            rows[turn,count]=(route,work[2],work[3],work[4])
    return rows


def render(rows):
    out=["# How easily does the strongest shortcut disappear?","",
        "The [cross-system comparison](OVERLAP.md) singled out N3 on P3 after measurement. "
        "This stress test deliberately revisits that pair. Flip the highest bit of one byte at the midpoint "
        "of each of several equal intervals across the million-byte input. The original disturbances remain part "
        "of the fixture. Check every answer against both Python implementations.","",
        "These are work counts on the two data turns, with the released FirstStep 0.3.0 Mac module. "
        "A skipped update still needs a byte check. Native counts the bytes left for the compiled tail. "
        "These counts do not measure elapsed time.","",
        "| Changed bytes | Skipped 1 | Skipped 2 | Native 1 | Native 2 | Regions 1 | Regions 2 |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for count in COUNTS:
        cells=[f"{rows[turn,count][field]:,}" for field in (1,2,3) for turn in (1,2)]
        out.append(f"| {count} | "+" | ".join(cells)+" |")
    out.extend(["","At 28 added changes both turns still skipped over 98% of the updates. "
        "At 32 changes the two turns diverged. At 40 and every larger tested count neither skipped a region. "
        "The [scanner](pieces.rs) keeps at most 32 regions and imposes a minimum region size and minimum total coverage. "
        "The [executor](stitch.rs) also limits gaps and probe work. Change locations interact with the original "
        "disturbances, so this is not a general cutoff at 40 errors.","",
        "In a full checkout, run `python3 -IBS -bb disturbances.py verify /path/to/module-folder` with the "
        "[Mac build](USAGE.md) used for the [original results](RESULTS.md)."])
    return "\n".join(out)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","verify"))
    cli.add_argument("folder",type=Path)
    a=cli.parse_args()
    location=a.folder.resolve()
    sys.path.insert(0,str(location))
    import firststep
    binary=Path(firststep.__file__).resolve()
    assert binary.parent==location
    for turn in (1,2):
        with (HERE/f"measurements/pass-{turn}.jsonl").open(encoding="ascii") as f:
            assert m.json.loads(next(f))["binaries"]["new"]==m.m.digest(binary)
    result=render(collect(firststep)).encode("utf-8")
    file=HERE/"DISTURBANCES.md"
    if a.mode=="write":
        file.write_bytes(result)
    else:
        assert file.read_bytes()==result
    print("Checked 32 exact answers against two independent Python implementations")
