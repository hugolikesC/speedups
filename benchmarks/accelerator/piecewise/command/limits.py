"""Check exact input size, arithmetic and tree limits against the packaged executable."""
from argparse import ArgumentParser
import json
from pathlib import Path
from subprocess import PIPE, run


def exercise(binary):
    count = 0
    def check(data, answer):
        nonlocal count
        r = run([str(binary)], input=data, stderr=PIPE, stdout=PIPE, timeout=10)
        if answer is None:
            assert r.returncode == 2 and r.stderr and not r.stdout, (count, r)
        else:
            assert r.returncode == 0 and not r.stderr and r.stdout == f"{answer}\n".encode("ascii"), (count, r)
        count += 1

    def formula(n, e, answer):
        check(json.dumps([n, e]).encode("ascii"), answer)

    full = b'[4,["-",0,["*","x","x"]]]'.ljust(65536)
    check(full, -14)
    check(full + b" ", None)
    for sign in (-1, 1):
        formula(10**15, sign * 10**6, sign * 10**21)
        formula(0, sign * (10**6 + 1), None)
        formula(2, ["if", "<", sign * 10**30, 0, 0, -10**6, 1], -999999 if sign < 0 else 2)
        formula(0, ["if", "<", sign * (10**30 + 1), 0, 0, 2, 3], None)
    power = "x"
    for _ in range(7):
        power = ["*", "x", power]
    formula(73, power, sum(i**8 for i in range(73)))
    formula(0, ["*", "x", power], None)
    deep = 1
    for _ in range(23):
        deep = ["+", 1, deep]
    formula(9, deep, 216)
    formula(0, ["+", deep, 1], None)

    def terms(n):
        if n == 1:
            return 1
        return ["+", terms(n // 2), terms(n - n // 2)]

    formula(11, terms(48), 528)
    formula(0, terms(49), None)
    print("Checked", count, "limit cases")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    exercise(p.parse_args().binary.resolve(strict=True))
