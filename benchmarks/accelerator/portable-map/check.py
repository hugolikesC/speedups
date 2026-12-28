"""Synthetic sources, artificial clocks and deliberately invalid evidence. No timings."""
from collections import Counter
from contextlib import contextmanager, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver
import execution as ex
import probes
import protocol as p
from protocol import need
import tables

GOOD = """
def run(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("short")
    return result
"""
APP = """
def unique(seed, n):
    return tuple(ITEM for i in range(n))
def convert(x):
    return ANSWER
def fast(items):
    return tuple(map(convert, items))
"""


def rejects(call):
    try:
        call()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("invalid evidence accepted")


def traffic():
    need([len(tuple(p.requests(stage))) for stage in p.SEEDS] == [324, 2592], "job count")
    need(len(p.DEV) == 27 and len(p.CONFIRM) == 72 and not set(p.DEV) & set(p.CONFIRM)
         and p.DEV[::9] == ("A", "AK", "BU") and p.CODES[-1] == "CU", "split")
    for n in p.SIZES:
        a, b, c, d = ex.layouts("A", 10, n)
        need(len(a) == len(b) == len(c) == len(d) == n and len(set(b)) == n and
             set(Counter(a).values()) == {16} and c[n//2:]+c[:n//2] == d and
             len(set(c[:n//2])) == max(1, n//32) and len(set(c[n//2:])) == n//2 and
             not set(c[:n//2]).intersection(c[n//2:]), "traffic")
    for batch in ((1, -3), (b"ab", b"ab"), ("éa", "🙂🙂")):
        new = ex.fresh(batch)
        need(ex.equal(new, batch) and batch is not new, "caller copy")
        if type(batch[0]) is not int:
            need(all(x is not y for x, y in zip(new, batch)), "cached key")
    need(not ex.equal((True,), (1,)) and not ex.equal([1], (1,)), "type equivalence")


def safety():
    need(probes.structural(GOOD.encode()) is None, "rejected ordinary definitions")
    for bad in ("x=1", "def run(a, b=0): return ()", "def run(a): pass",
                "def run(a,b): import os", "def run(a,b): return id(a)", "def bad("):
        need(probes.structural(bad.encode()) in p.STATIC, "missed malformed entry")
    short = probes.exercise(lambda f, xs: tuple(map(f, xs)))
    need(all(short[c] == "error" for c in p.CASES if c.startswith("stop-")), "short map")
    sampled = probes.exercise(lambda f, xs: (f(xs[0]), tuple(f(x) for x in xs))[1] if xs else ())
    need(sampled["equal"] == "count", "extra work")
    reverse = probes.exercise(lambda f, xs: tuple(f(x) for x in reversed(xs))[::-1])
    need(reverse["change"] == reverse["mixed"] == "order", "call order")

    def unsafe(f, xs):
        table = {x: f(x) for x in dict.fromkeys(xs)}
        return tuple(map(table.__getitem__, xs))

    wrong = probes.exercise(unsafe)
    need(wrong["opaque"] == "touched" and wrong["late-mixed"] == "wrong", "unsafe reuse")


@contextmanager
def fixture(folder):
    """Replace just the application pool and stage sizes for this miniature recording."""
    old = p.HERE, p.POOL, p.DEV, p.CONFIRM
    entries = folder / "entries"
    try:
        p.DEV, p.CONFIRM = tuple("ABC"), tuple("JKL")
        for code in "ABCDEFGH":
            dest = entries / code
            dest.mkdir(parents=True)
            (dest / "candidate.py").write_text(
                GOOD if code not in "GH" else ("raise AssertionError" if code == "H" else
                                              "def run(f, xs): return ()"), encoding="ascii")
        p.HERE, p.POOL = folder, folder / "pool"
        candidates = {c: p.pin(entries/c/"candidate.py") if c in tuple("ABCDEFGH") else None
                      for c in p.CODES}
        lock = dict(candidates=candidates, rejected={"H": "review exclusion"},
                    controls={}, applications={})
        for name in p.SHARED:
            dest = p.POOL / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            text = GOOD.replace("run(", "map_once(") if name.startswith("frozen/") else (
                GOOD.replace("run(", "direct(") + GOOD.replace("run(", "keys("))
            dest.write_text(text, encoding="ascii")
            lock["controls"][name] = p.pin(dest)
        for code in p.DEV + p.CONFIRM:
            item, answer = {"int": ("seed+i", "x % 7"), "str": ("str(seed+i)", "x[::-1]"),
                            "bytes": ("str(seed+i).encode()", "x.upper()")}[p.KIND[code]]
            dest = p.POOL / "entries" / code / "application.py"
            dest.parent.mkdir(parents=True)
            dest.write_text(APP.replace("ITEM", item).replace("ANSWER", answer), encoding="ascii")
            lock["applications"][code] = p.pin(dest)
        yield entries, lock
    finally:
        p.HERE, p.POOL, p.DEV, p.CONFIRM = old


def record(lock, entries, checks, choice):
    panel = ex.register(lock, checks, choice)
    stage = p.stage(choice)
    p.save(p.HERE / (stage+"jobs.json"), panel)
    data = []
    for check, tag in zip(checks, ("313", "315")):
        tick = count(30, 100).__next__
        rec = ex.collect(lock, entries, checks, choice, panel, check["runtime"], tick, False)
        p.save(p.HERE / (stage+tag+".json"), rec)
        data.append(rec)
    rows, eligible, problems = p.pair(data, lock, checks, choice, panel)
    need(not problems and eligible == list("ABCDEF" if choice is None else "ABCDE"), "eligibility")
    need(rows[0][2][0]["Map"] == 100 and
         data[0]["results"][0]["order"] == data[1]["results"][0]["order"][::-1], "schedule")
    first = p.HERE / (stage+"313.json")
    driver.inspect(first, lock, entries, False)
    ex.replay(data[0], lock, entries, checks, choice, panel, False)
    need("0/" + str(len(rows)) + "/0" in "\n".join(tables.render(data, lock, checks, choice, panel)),
         "unrounded ties")
    return data, panel


def faults(data, lock, checks, choice, panel):
    a, b = data
    rejects(lambda: p.pair((b, a), lock, checks, choice, panel))
    r = deepcopy(a)
    row = r["results"][0]
    for bad in (0, True, 0.5, -1, 2**63, "late", [0, "wrong"], [1, "other"]):
        row["ns"][0] = bad
        rejects(lambda: p.validate(r, lock, checks, choice, panel))
    row["ns"][0] = 100
    row["order"].reverse()
    rejects(lambda: p.validate(r, lock, checks, choice, panel))
    row["order"].reverse()
    row["ns"][row["order"].index("A")] = [20, "wrong"]
    row["ns"][row["order"].index("Map")] = "import"
    rows, eligible, failures = p.pair([r, b], lock, checks, choice, panel)
    need("A" not in eligible and len(failures) == 2 and
         tables.metrics(rows, 0, "B", "Map")[1] == "incomplete", "failed output and control")
    if choice is not None:
        report = "\n".join(tables.render([r, b], lock, checks, choice, panel))
        need("No replacement" in report and "wrong" in report and "import" in report,
             "lost primary failure")
    row["input"] = p.mark("changed")
    rejects(lambda: p.validate(r, lock, checks, choice, panel))
    altered = deepcopy(panel)
    altered["jobs"][0]["size"] = 16.0
    rejects(lambda: p.validate_panel(altered, lock, checks, choice))


def run(folder):
    with fixture(folder) as (entries, lock):
        checks = []
        for tag in p.BUILDS:
            rt = dict(python=tag+".2", os="Darwin", machine="arm64", hash_seed=p.HASH_SEED)
            check = probes.collect(lock, entries, rt, False)
            checks.append(check)
            p.save(folder / ("probes"+tag.replace(".", "")+".json"), check)
        need(p.qualified(checks, lock) == tuple("ABCDEF") and
             checks[0]["slots"]["H"] == "excluded" and checks[1]["slots"]["I"] == "missing" and
             "wrong" in checks[0]["slots"]["G"].values(), "slots")
        changed = deepcopy(checks)
        changed[1]["slots"]["E"] = {"empty": "wrong"}
        need(p.qualified(changed, lock) == tuple("ABCDF"), "one-build disqualification")
        dev, panel = record(lock, entries, checks, None)
        faults(dev, lock, checks, None, panel)
        choice = p.choose(dev, lock, checks, panel)
        need(choice["picks"] == list("ABCDE"), "tie order")
        row = dev[1]["results"][0]
        row["ns"][row["order"].index("F")] = 99
        need(p.choose(dev, lock, checks, panel)["picks"] == list("FABCD"), "summed ranking")
        path = folder / "selection.json"
        p.save(path, choice)
        need(p.selected(lock, checks) == choice, "selection lock")
        confirm, jobs = record(lock, entries, checks, choice)
        faults(confirm, lock, checks, choice, jobs)
        rejects(lambda: p.save(path, choice))
        path.write_bytes(path.read_bytes().replace(b'"picks"', b'"other"'))
        rejects(lambda: p.read(path))
        path.unlink()
        p.save(path, dict(choice, picks=choice["picks"][::-1]))
        rejects(lambda: p.selected(lock, checks))


def main():
    traffic()
    safety()
    with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
        run(Path(tmp))
    print("Verified synthetic schedules, probes, both stages, selection, failure reports and replay.")


if __name__ == "__main__":
    main()
