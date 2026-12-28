"""Small protocol checks using archived engines, synthetic apps and a counter."""
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count
import argparse
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables


CASE = """
def label():
    return "Synthetic labels"

def k():
    return 3

def cases(seed):
    state = () if family == "PLAIN" else (("rate", 8), ("bias", 2))
    result = {}
    for kind in ("ordinary", "adverse"):
        frames = []
        for i in range(8):
            delta = (("rate", i),) if state else ()
            stride = 1 if kind == "ordinary" else 2
            items = tuple((seed+stride*i+j)%13 for j in range(128))
            frames.append((delta, items))
        result[kind] = state, tuple(frames)
    return result

def score(x, read=None):
    if x == 15:
        if code == "D": raise IndexError
        if code == "F": return True
        if code == "I":
            try: read("missing")
            except KeyError: pass
        if code in ("G","H"): return 513
    return x+(read("rate" if x%2 else "bias") if read is not None else 0)

def post(x):
    return x//2

def special(data):
    state = dict(data[0])
    out = []
    for delta, items in data[1]:
        state.update(delta)
        values = tuple((x+(state.get("rate" if x%2 else "bias",0)))//2 for x in items)
        if family == "RANK":
            values = tuple(sorted(range(len(items)), key=lambda i:(-values[i],i))[:k()])
        out.append(values)
    return tuple(out)
"""


def mock(src, root):
    contracts = {}
    for index, c in enumerate(d.CODES):
        size = (12 if c == "E" else 16) if index < 33 else 0
        contracts[c] = dict(size=size, octets=bool(size) and c != "G",
                            reason="accepted" if size else "negative",
                            evidence="Synthetic generator bound for testing all offered integer codes. "*2,
                            edge="Test the highest code at each replacement.")
        if index < 9:
            text = f"family={d.FAMILY[c]!r}\ncode={c!r}\n"+CASE
        else:
            text = "raise ValueError('stand-in')" if size else "raise KeyboardInterrupt"
        src[d.path_for(c)] = text.encode("ascii")
    file = root/"standins.json"
    file.write_bytes(d.wire(contracts))
    return file


def schedule():
    for c in d.CODES:
        for seed, kind in d.JOBS:
            order = d.orders(c, f"{seed}/{kind}")
            measured = order[1:]
            d.need(all(sorted(col) == list("012345") for col in zip(*measured)), "positions")
            pairs = Counter((x, y) for seq in measured for x, y in zip(seq, seq[1:]))
            d.need(len(pairs) == 30 and all(v == 1 and x != y for (x, y), v in pairs.items()), "pairs")
            ns = [[100*i+int(x) for x in row] for i, row in enumerate(order)]
            d.need(tables.medians(dict(order=order, ns=ns)) == tuple(range(700, 712, 2)), "median")


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("incorrect evidence accepted")


def exercise(root, review):
    args = ["--contracts", str(review)]
    d.main([*args, "--freeze"])
    d.main([*args, "--check"])
    contracts, _, lock = d.source_lock(None, review)
    prior = d.registered(lock, contracts)
    rows = prior["slots"]
    d.need([c for c in d.CODES if rows[c]["status"] == "eligible"] == list("ABCG"), "admission")
    for c, reason in (("D", "score-IndexError"), ("E", "range"), ("F", "score-TypeError"),
                      ("H", "octet"), ("I", "read")):
        for r in rows[c]["jobs"].values():
            witness = r["domain"]["errors"][reason]
            d.need(witness[0] > 0 and (reason == "range" or witness == [8, 0, 15]), "full sweep")
    for job in rows["G"]["jobs"].values():
        checks = job["domain"]
        d.need(checks["visits"] == 128 and checks["unused"] == 24, "unused key count")
    tables.main([*args, "--coverage"])
    path = root/"py313.json"
    env = dict(build="313", micro=1, machine="arm64", system="Darwin", hash_seed=d.HASH)
    real = d.environment
    with (patch.object(d, "environment", lambda data=None: real(data or env)),
          patch.object(d, "perf_counter_ns", count(10, 23).__next__)):
        d.main([*args, "--measure", "--out", str(path)])
    d.main([*args, "--replay", str(path)])
    good = d.read(path)
    d.need(all(good["slots"][c]["status"] == "ok" for c in "ABCG"), "comparison")
    other = deepcopy(good)
    other["runtime"]["build"] = "315"
    d.save(root/"py315.json", other)
    d.main([*args, "--verify", str(path), str(root/"py315.json")])
    with redirect_stdout(StringIO()) as out:
        tables.main(args)
    d.need("16 streams per build" in out.getvalue() and "score-IndexError" in out.getvalue(),
           "report structure")
    report = root/"report.md"
    report.write_bytes(out.getvalue().encode("utf-8"))
    tables.main([*args, "--check", str(report)])
    cell = next(iter(good["slots"]["A"]["jobs"].values()))
    cell["ns"][3][5] = False
    reject(d.validate, good, lock, prior)
    cell["ns"][3][5] = 23
    cell["order"][2] = cell["order"][1]
    reject(d.validate, good, lock, prior)
    review.write_bytes(review.read_bytes()+b"\n")
    reject(d.source_lock, None, review)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=d.REPO)
    args = parser.parse_args()
    schedule()
    src = d.archive(args.repo, apps=False)
    with TemporaryDirectory(dir=d.HERE) as tmp:
        root = Path(tmp)
        review = mock(src, root)
        for name in d.SOURCES:
            shutil.copyfile(d.HERE/name, root/name)
        with (patch.object(d, "HERE", root), patch.object(d, "archive", lambda repo: src),
              (root/"test.log").open("w") as log, redirect_stdout(StringIO()), redirect_stderr(log)):
            exercise(root, review)
    print("Passed synthetic domain, compiled engine, scheduling, playback and evidence checks.")


if __name__ == "__main__":
    main()
