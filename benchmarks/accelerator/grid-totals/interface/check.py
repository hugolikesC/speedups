"""Verify both public paths on the application, generated and closed-form inputs."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from validate import cases
from speedups.accelerator import Accelerator
from speedups.grid import grid_sum


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    engine = Accelerator(verify=True)
    count = 0
    for group,label,job,want in cases():
        a = grid_sum(*job)
        b = engine.grid_sum(*job)
        assert type(a) is type(b) is int and a == b == want, (group,label,job,want,a,b)
        count += 1
    assert count == 2452
    print("Verified both public paths on",count,"grids")


if __name__ == "__main__":
    check()
