"""Examples and a smoke test. No downloads or third-party libraries."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import speedups_batch as batch

CASES = (
    ("rect", ((2,5),(3,-1),(2,7)), ((0,3,2,3),(1,3,-1,4)), ((2,12),(2,6))),
    ("text", b"banana", ((0,6,b"ana"),(1,4,b"na")), (2,1)),
    ("reach", ((1,), (2,0), (), ()), ((0,2),(2,0),(3,3)), (True,False,True)),
    ("span", (8,-3,5,2), ((0,4),(2,4),(3,3)), ((-3,8,12),(2,5,7),(None,None,0))),
)


def check(program):
    for kind, data, queries, expected in CASES:
        for method in ("auto","0","1","2","3","4","5"):
            ans = batch.solve(kind,data,queries,program=program,method=method)
            if repr(ans)!=repr(expected):
                raise ValueError((kind,method,ans,expected))
        print(kind,ans)
    print("All 28 example calls passed.")


if __name__=="__main__":
    check(Path(sys.argv[1]) if len(sys.argv)>1 else batch.DEFAULT)
