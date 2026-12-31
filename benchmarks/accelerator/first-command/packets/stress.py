"""Exercise the command with mixed inputs, including late errors."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure


def check(binary):
    n=0
    for name in measure.NAMES:
        cases=measure.single.load(HERE/"challenges"/name/"stress.py").cases()
        assert len(cases)==len({t[0] for t in cases})==8
        assert sum(y is None for _,x,y in cases)==4
        for k,raw,expected in cases:
            assert type(raw) is bytes and len(raw)<40960
            p=subprocess.run([binary,"-"],input=raw,capture_output=True,timeout=10)
            if expected is None:
                assert p.returncode and p.stderr and not p.stdout,(name,k,p.returncode,p.stdout[:120])
            else:
                assert (p.returncode,p.stdout,p.stderr)==(0,expected,b""),(name,k,p.stderr,p.stdout[:100],expected[:100])
            n+=1
    print(n,"batch input tests passed")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    check(p.parse_args().binary.absolute())
