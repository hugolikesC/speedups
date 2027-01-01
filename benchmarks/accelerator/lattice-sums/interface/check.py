"""Run the public validator and the independently verified calculation on all cases."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from model import all_cases
from check_phase import more
from probes import known
from speedups.accelerator import Accelerator
from speedups.paired import paired_sum


def sample():
    yield from all_cases()
    yield from known()
    for j, (job, want) in enumerate(more()):
        yield "phase", j, job, want


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    checked = Accelerator(verify=True)
    count = 0
    for group, label, job, want in sample():
        a = paired_sum(*job)
        b = checked.paired_sum(*job)
        assert a == b == want and type(a) is type(b) is int, (group, label, job, want, a, b)
        count += 1
    assert count == 5052+96+9000
    return count


if __name__ == "__main__":
    print("Two public paths match on", check(), "jobs")
