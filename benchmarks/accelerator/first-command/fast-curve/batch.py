"""One new process handling a complete packet through the 0.28.0 Python function."""
import json
import os
import sys

base = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(base, "../../../..")))
from speedups.piecewise import piecewise_sum


def tree(item):
    return tuple(map(tree, item)) if type(item) is list else item


with open(sys.argv[1], "rb") as f:
    answers = []
    for line in f:
        length, expr = json.loads(line)
        answers.append(str(piecewise_sum(length, tree(expr))))
print("\n".join(answers))
