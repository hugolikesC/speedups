"""Check a compiled command from a fresh process using prepared JSON on stdin."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cases


def check(binary,seq,expected):
    n=0
    for j in seq:
        result=subprocess.run([binary,j["source"],"-"],input=cases.packed(j["tables"]),
                              timeout=30,capture_output=True)
        if result.returncode or result.stdout!=(j["answer"]+"\n").encode() or result.stderr:
            raise RuntimeError((j["id"],result.returncode,result.stdout[:200],result.stderr[:200]))
        n+=1
    assert n==expected
    print(n,"fresh command checks passed")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("--history",action="store_true")
    opts=p.parse_args()
    check(opts.binary.absolute(),cases.validation(),612)
    if opts.history:
        check(opts.binary.absolute(),cases.dev(cases.transfer.prepare()),124)
