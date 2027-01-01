"""Check the two public ways to answer formulas and rejection of invalid input."""
from pathlib import Path
import sys
import warnings

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from screen import forms,read
from examples import checked
from extra import challenges
from speedups.formula import sum_formula
from speedups.accelerator import Accelerator


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    fast = Accelerator(verify=True)
    total = valid = 0
    def inputs():
        for _,s,p in forms(909119):
            yield s,p
        yield from challenges()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",SyntaxWarning)
        for s,p in inputs():
            total += 1
            try:
                request = read(s,p)
            except (ValueError,TypeError):
                for fn in (sum_formula,fast.sum_formula):
                    try:
                        fn(s,p)
                    except (ValueError,TypeError):
                        continue
                    raise AssertionError((s,p))
                continue
            want = checked(request)
            got = sum_formula(s,p)
            verified = fast.sum_formula(s,p)
            assert type(got) is type(verified) is int and got==verified==want,(s,p,want,got,verified)
            valid += 1
    assert total==13894
    print("Two public paths checked",total,"formulas,",valid,"valid inputs")


if __name__ == "__main__":
    check()
