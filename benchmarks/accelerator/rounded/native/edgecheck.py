"""Target signed rounding, large totals and exact intermediate arithmetic."""
from argparse import ArgumentParser
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from corpus import checked, request, model, NAMES
from check import methods


def records():
    general = methods()["CR"]
    for key in NAMES:
        cases = runpy.run_path(str(HERE / "edges" / key / "cases.py"))["cases"]()
        assert type(cases) is tuple and len(cases) == len(set(cases)) == 24, key
        for i, args in enumerate(cases):
            assert type(args) is tuple
            model.validate(*args)
            want = model.oracle(*args)
            assert general(*args) == want, (key, i, args)
            if args[0] <= 256:
                assert model.direct(*args) == want
            yield request(f"{key}/{i}", args, want, [])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    args = p.parse_args()
    rows = list(records())
    checked(args.binary, "check", rows)
    print("Checked", len(rows), "additional inputs against all 24 Go methods")
