"""Use archived package bytes, synthetic applications and a counter. No study workloads."""
import argparse
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
from itertools import count
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables


MOCK = """
def label():
    return "Sample inventory"

def k():
    return 7

def cases(seed):
    start = () if plain else (("rate", 2), ("high", 3))
    out = {}
    for load in ("ordinary", "adverse"):
        frames = []
        for i in range(8):
            updates = () if plain else (("rate", i//2),)
            keys = tuple((seed+j+i//2)%31 if load=="ordinary" else seed+i*128+j
                         for j in range(128))
            frames.append((updates, keys))
        out[load] = start, tuple(frames)
    return out

def score(x, *read):
    if plain:
        return x*3
    return x + read[0]("rate" if x%4 else "high")

def post(x):
    return x//7

def special(data):
    raise AssertionError("unexpected")
"""


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("bad row accepted")


def gates():
    cases = {}
    for code in d.SLOTS:
        for kind, cap in d.jobs(code):
            schedule = d.orders(code, kind, cap)
            rows = schedule[1:]
            d.need(all(sorted(row) == list("0123") for row in rows), "permutation")
            d.need(all(sorted(col) == list("0123") for col in zip(*rows)), "position")
            d.need(len({p for row in rows for p in zip(row, row[1:])}) == 12, "neighbors")
            times = [[100*i+int(digit) for digit in seq] for i, seq in enumerate(schedule)]
            d.need(tables.median(dict(order=schedule, ns=times)) == (500, 502, 504, 506),
                   "warm-up or scheduling")
            cases[code, kind, cap] = [(151, 113, 100, 95)]*2
    d.need(len(cases) == 42 and tables.decisions(cases)[0], "exact margin")
    for pressure, replacement in ((("G", "ordinary", 16), 201),
                                  (("BW", "adverse", 1), 201),
                                  (("G", "ordinary", 4096), 96),
                                  (("H", "adverse", 4096), 191)):
        copy = deepcopy(cases)
        copy[pressure][1] = (23, 25, 100, replacement)
        d.need(not tables.decisions(copy)[0], "a failing build")
    for c in d.SLOTS:
        cases[c, "adverse", 4096][0] = (11, 12, 100, 100)
    d.need(not tables.decisions(cases)[0], "strict majority")
    del cases["G", "adverse", 1]
    d.need(not tables.decisions(cases)[0], "missing job")


def workflow(root):
    command = d.main
    command(["--freeze"])
    command(["--check"])
    lock = d.locked(d.archive(None))
    intake = d.registered(lock)
    d.need(all(row["status"] == "eligible" for row in intake["entries"].values()),
           "synthetic inputs")
    for tag in d.BUILDS:
        fake = dict(build=tag, micro=1, system="Darwin", machine="arm64", hash_seed=d.HASH)
        path = root/f"py{tag}.json"
        with (patch.object(d, "env", lambda: fake),
              patch.object(d, "perf_counter_ns", count(10, 17).__next__)):
            command(["--measure", "--out", str(path)])
        command(["--verify", str(path)])
        if tag == "313":
            command(["--replay", str(path)])
        record = d.read(path)
        d.need(all(row["status"] == "ok" for row in record["entries"].values()), "checked run")
        job = record["entries"]["G"]["jobs"]["ordinary/16"]
        job["ns"][1][0] = True
        reject(d.validate, record, lock, intake)
        job["ns"][1][0] = 17
        job["work"]["Checked"]["post"] -= 1
        reject(d.validate, record, lock, intake)
        job["work"]["Checked"]["post"] += 1
        del record["entries"]["G"]["jobs"]["ordinary/16"]
        reject(d.validate, record, lock, intake)
    with redirect_stdout(StringIO()) as out:
        tables.main([])
    d.need("Keep the current default" in out.getvalue() and "Pressure repeats" in out.getvalue(),
           "rendering")
    report = root/"RESULTS.md"
    report.write_bytes(out.getvalue().encode("utf-8"))
    tables.main(["--check", str(report)])
    different = dict(d.archive(None))
    different[d.application("H")] += b"\n"
    reject(d.locked, different)
    different[d.application("H")] = b"raise RuntimeError\n"
    with d.runtime(different) as rt:
        d.need(d.failure(d.run(rt, "H")), "import failure")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=d.REPO)
    args = parser.parse_args()
    gates()
    archive = d.archive(args.repo, apps=False)
    sample = ("G", "H", "I")
    for code in sample:
        text = "plain = "+str(code == "G")+"\n"+MOCK
        archive[d.application(code)] = text.encode("utf-8")
    with TemporaryDirectory(dir=d.HERE) as tmp:
        root = Path(tmp)
        for name in d.FILES:
            shutil.copyfile(d.HERE/name, root/name)
        with (patch.object(d, "HERE", root), patch.object(d, "SLOTS", list(sample)),
              patch.object(d, "archive", lambda repo: archive),
              redirect_stdout(StringIO()), redirect_stderr(StringIO())):
            workflow(root)
    print("Archived API, all families, synthetic replay, selection boundaries and failure checks passed.")


if __name__ == "__main__":
    main()
