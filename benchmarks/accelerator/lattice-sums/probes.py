"""Independent paired-floor examples with known answers, including long periods."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import NAMES, load, validate, direct, geometry, cubic, FOURTH, reference_fourth


def known(keys=NAMES):
    for key in keys:
        cases = load("cases",key)["cases"]()
        assert type(cases) is tuple and len(cases) == 4
        for j,(label,*params,want) in enumerate(cases):
            job = tuple(params)
            validate(*job)
            assert type(want) is int
            yield key, j, job, want


def check(keys=NAMES):
    if not __debug__:
        raise RuntimeError("enable assertions")
    methods = {k: load("solvers",k)["solve"] for k in NAMES}
    issues = []
    for key,j,job,want in known(keys):
        if job[0] <= 2000:
            assert direct(*job) == want,(key,j)
        assert geometry(*job,cubic,reference_fourth) == want,(key,j)
        assert geometry(*job,cubic,FOURTH) == want,(key,j)
        for name,fn in methods.items():
            try:
                answer = fn(*job,cubic,FOURTH)
                assert type(answer) is int and answer == want
            except Exception as error:
                issues.append((name,key,j,type(error).__name__))
    return issues


if __name__ == "__main__":
    print("Additional discrepancies",check())
