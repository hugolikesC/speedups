"""Launch target for trusted, generated benchmark inputs only."""
import json
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
method, name, path = sys.argv[1:]
if method in ("Public", "Checked"):
    sys.path.insert(0, os.path.abspath(os.path.join(here, "../../../..")))
    if method == "Public":
        from speedups.piecewise import piecewise_sum as compute
    else:
        sys.path.insert(0, here)
        from speedups.piecewise import _solve, _validate
        from product import eligible, total

        def compute(n, e):
            _validate(n, e)
            return total(n, e) if eligible(e) else _solve(n, e)
elif method in ("Literal", "Specialist") and name.isascii() and name.isalpha():
    if method == "Literal":
        sys.path.insert(0, os.path.join(here, "apps", name))
        from workload import direct as compute
    else:
        sys.path.insert(0, os.path.join(here, "custom", name))
        from specialist import solve as compute
else:
    raise ValueError("unknown benchmark method or application")


def tree(e):
    return tuple(map(tree, e)) if type(e) is list else e


with open(path, "rb") as source:
    length, expr = json.load(source)
print(compute(length, tree(expr)))
