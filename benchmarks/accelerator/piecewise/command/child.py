"""Read one trusted, generated problem for the Python comparison."""
import json
import os
import sys

method, name, filename = sys.argv[1:]
base = os.path.dirname(os.path.abspath(__file__))
if method == "Python":
    sys.path.insert(0, os.path.abspath(os.path.join(base, "../../../..")))
    from speedups.piecewise import piecewise_sum as compute
elif name.isascii() and name.isalpha() and method in ("Literal", "Specialist"):
    if method == "Literal":
        sys.path.insert(0, os.path.join(base, "..", "applications", name))
        from workload import direct as compute
    else:
        sys.path.insert(0, os.path.join(base, "..", "specialists", name))
        from specialist import solve as compute
else:
    raise ValueError("unexpected job or method")


def tree(e):
    return tuple(map(tree, e)) if type(e) is list else e


with open(filename, "rb") as file:
    n, expr = json.load(file)
print(compute(n, tree(expr)))
