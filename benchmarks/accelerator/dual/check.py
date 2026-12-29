"""Synthetic sources, artificial clocks and deliberately invalid evidence. No timings."""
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
import admission
import protocol as p
from protocol import need
import tables

GOOD = """
def run(prepare, finish, items):
    result = tuple(map(finish, map(prepare, items)))
    if len(result) != len(items):
        raise RuntimeError("short")
    return result
"""
APP = """
def make(seed, n, k):
    return tuple(ITEM for i in range(n))
def prepare(x):
    return MID
def finish(x):
    return x
def fast(items):
    return tuple(map(finish, map(prepare, items)))
"""


def rejects(call):
    try:
        call()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("invalid evidence accepted")


def safety():
    need(admission.structural(GOOD.encode()) is None, "rejected definitions")
    for bad in ("x = 1", "def run(a, b): return ()", "def run(a,b,c): import os",
                "def run(a,b,c): return id(a)", "def bad("):
        need(admission.structural(bad.encode()), "admitted broken method")
    jobs = list(p.requests("dev"))
    need(len(jobs) == 324 and len(list(p.requests("confirm"))) == 2592, "schedule sizes")
    need(not set(p.DEV).intersection(p.CONFIRM), "split")
    for job in jobs[:12]:
        need(sorted(ex.permutation(job)) == list(range(job["size"])), "permutation")


@contextmanager
def fixture(folder):
    """Replace just the application pool and stage sizes for this miniature recording."""
    old = p.HERE, p.POOL, p.DEV, p.CONFIRM
    entries = folder / "entries"
    try:
        p.DEV, p.CONFIRM = tuple("AEI"), tuple("JNR")
        for code in "ABCDEFGH":
            dest = entries / code
            dest.mkdir(parents=True)
            (dest / "candidate.py").write_text(
                GOOD if code not in "GH" else ("raise AssertionError" if code == "H" else
                                              "def run(f, g, xs): return ()"), encoding="ascii")
        p.HERE, p.POOL = folder, folder / "pool"
        candidates = {c: p.pin(entries/c/"candidate.py") if c in tuple("ABCDEFGH") else None
                      for c in p.CODES}
        lock = dict(candidates=candidates, rejected={"H": "review exclusion"},
                    controls={}, applications={})
        for name in p.SHARED:
            dest = p.HERE / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            text = GOOD.replace("run(", "map_stages(") if name.startswith("frozen/") else (
                GOOD.replace("run(", "direct(") + GOOD.replace("run(", "keys("))
            dest.write_text(text, encoding="ascii")
            lock["controls"][name] = p.pin(dest)
        for code in p.DEV + p.CONFIRM:
            kind = p.KIND[code]
            decode = {"int": "x", "str": "int(x)", "bytes": "int(x)"}[kind]
            def cast(expr, name):
                return {"int": expr, "str": f"str({expr})", "bytes": f"str({expr}).encode()"}[name]
            # The residue occupies the bottom four decimal digits.
            item = cast("(seed % 1000) * 100000000 + i * 10000 + i % k", kind)
            middle = cast(decode + " % 10000", p.PREPARED[code])
            dest = p.POOL / "entries" / code / "application.py"
            dest.parent.mkdir(parents=True)
            dest.write_text(APP.replace("ITEM", item).replace("MID", middle), encoding="ascii")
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
    altered["jobs"][0]["size"] = 24.0
    rejects(lambda: p.validate_panel(altered, lock, checks, choice))


def run(folder):
    with fixture(folder) as (entries, lock):
        checks = []
        for tag in p.BUILDS:
            rt = dict(python=tag+".2", os="Darwin", machine="arm64", hash_seed=p.HASH_SEED)
            check = admission.collect(lock, entries, rt, False)
            checks.append(check)
            p.save(folder / ("probes"+tag.replace(".", "")+".json"), check)
        need(p.qualified(checks, lock) == tuple("ABCDEF") and
             checks[0]["slots"]["H"] == "excluded" and checks[1]["slots"]["I"] == "missing" and
             checks[0]["slots"]["G"].get("singleton") == "order", "slots")
        changed = deepcopy(checks)
        changed[1]["slots"]["E"] = {"empty": "length"}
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
    safety()
    with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
        run(Path(tmp))
    print("Verified synthetic schedules, probes, both stages, selection, failure reports and replay.")


if __name__ == "__main__":
    main()
