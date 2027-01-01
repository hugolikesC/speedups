"""Export trusted test data for the checked native JSON reader and library."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from corpus import model, NAMES
from check import batches
from edgecheck import records
sys.path.insert(0, str(HERE.parents[1] / "first-command" / "combined"))
from applications import added


def examples():
    for group in ("synthetic", "manual", "applications", "transfer"):
        for args, expected in batches(group):
            yield args, model.oracle(*args)
    for item in records():
        data = json.loads(item)
        args = tuple(data[k] for k in ("N", "A", "B", "D", "Weights"))
        yield args, int(data["Want"])
    for j, key in enumerate(NAMES):
        app = added(key)
        form = model.load("forms", key)
        for n in (8, 200000, 10**9, 10**15):
            for args in (form.typed(form.generate(519026+j, n)), app.rounded(158134+j, n)):
                model.validate(*args)
                yield args, model.oracle(*args)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    count = 0
    with args.dest.open("x", encoding="ascii") as f:
        for values, want in examples():
            print(json.dumps(values, separators=(",", ":")), want, sep="\t", file=f)
            count += 1
    assert count == 4992
    print(count, "checked library examples")
