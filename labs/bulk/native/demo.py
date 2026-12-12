"""Run from the parent of bulk with python3 -m bulk.native.demo LIBRARY."""
import sys

from .. import Bulk
from . import Panel


def run(path):
    rows = [
        {"area": "east", "ready": True,  "size": 3, "units": 7},
        {"area": "west", "ready": False, "size": 4, "units": 5},
        {"area": "east", "ready": None,  "size": 8, "units": 2},
        {"area": "east", "ready": False, "size": 7, "units": 4},
    ]
    index = Bulk.from_rows(rows, fields=["area"], metrics=["ready"],
                           numbers=["size"], weight="units")
    vote = index.metric("ready")
    columns = (index.match("area", "east"), index.number("size").ge(5))
    groups = (vote.yes, vote.no, vote.unknown)
    panel = Panel(index.n, columns, groups=groups, weight_planes=index.weight_planes)
    native = panel.native(path)
    filters = [((0,), ()), ((0, 1), ()), ((), (0,))]
    masks = (columns[0], columns[0] & columns[1], index.universe ^ columns[0])
    result = native.run(filters)
    if result != panel.python(filters):
        raise AssertionError("Python and native outputs differ")
    for row, mask in zip(result, masks):
        report = index.summarize(vote, mask)
        if tuple(row[2::2]) != report.rows or tuple(row[3::2]) != report.weight:
            raise AssertionError("bulk summary disagrees")
        print(row)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("expected path to shared library")
    run(sys.argv[1])
