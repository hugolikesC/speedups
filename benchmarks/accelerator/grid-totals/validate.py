"""Verify all general grid algorithms without importing any specialist shortcuts."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import NAMES, FAMILIES, load, generated, known, applications, fourth


def cases():
    yield from generated()
    yield from known()
    for group in FAMILIES:
        yield from applications(group,check_specialist=False)


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    methods = {k:load("solvers",k)["solve"] for k in NAMES}
    count = 0
    for group,label,job,want in cases():
        for k,fn in methods.items():
            value = fn(*job,fourth)
            assert type(value) is int and value == want, (k,group,label,job,value,want)
        count += 1
    assert count == 2452
    print(f"Verified {len(methods)} methods on {count} grid examples")


if __name__ == "__main__":
    check()
