"""Run the public validator and the independently verified calculation on all cases."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from control import sample
from speedups.accelerator import Accelerator
from speedups.tiered import tiered_sum


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    checked = Accelerator(verify=True)
    count = 0
    for group, label, job, want in sample():
        a = tiered_sum(*job)
        b = checked.tiered_sum(*job)
        assert a == b == want and type(a) is type(b) is int, (group, label, job, want, a, b)
        count += 1
    assert count == 3072
    return count


if __name__ == "__main__":
    print("Two public paths match on", check(), "jobs")
