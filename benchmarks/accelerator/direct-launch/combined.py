"""Check the two trusted Mac bundles on an isolated million-reading example."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import sys


def compare(launcher,engine):
    if "direct_launch" in sys.modules or "firststep" in sys.modules:
        raise RuntimeError("use a fresh interpreter")
    sys.path[:0]=[str(launcher),str(engine)]
    import direct_launch
    import firststep

    if (Path(direct_launch.__file__).resolve().parent!=launcher or
            Path(firststep.__file__).resolve().parent!=engine):
        raise RuntimeError("the supplied bundles did not provide both modules")
    data=bytes([1])*400000+bytes([7])+bytes([2])*599999
    rule=engine/"reading.py"
    answer=firststep.report(rule.read_bytes(),"reading",data,0)
    # Compute the sum independently from two arithmetic progressions.
    left=400000*400001//2
    middle=400007
    final=middle+2*599999
    right=599999*(middle+2+final)//2
    expected=((final,left+middle+right),63,(7,0,999993,0,2))
    if answer!=expected:
        raise ValueError("unexpected module result",answer)
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"levels.bin"
        path.write_bytes(data)
        argv=[str(engine/"firststep"),"--report","bytes",str(rule),"reading",str(path),"0"]
        result=direct_launch.run(argv)
    line=" ".join(map(str,(answer[1],*answer[2])))
    if result!=(0,(line+"\n"+repr(answer[0])+"\n").encode("ascii"),b""):
        raise ValueError("unexpected command response",result)
    print(f"CPython {sys.version.split()[0]} verified the module, command and independent sum")
    print(f"Final level {final:,}, cumulative level {answer[0][1]:,}, skipped updates {answer[2][2]:,}")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("launcher",type=Path,help="extracted Direct Launch 0.1.0 macOS folder")
    cli.add_argument("engine",type=Path,help="extracted FirstStep 0.3.0 macOS folder")
    a=cli.parse_args()
    compare(a.launcher.resolve(strict=True),a.engine.resolve(strict=True))
