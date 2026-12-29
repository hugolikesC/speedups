"""Small synthetic checks only. Never open submissions or read a performance clock."""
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
import methods
import probes
import protocol as p
import tables

GOOD = b"def run(f, g, items):\n    return tuple(map(g, map(f, items)))\n"


def rejects(call):
    try:
        call()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("invalid evidence accepted")


def basic():
    assert probes.structural(GOOD) is None
    for bad in (b"x=1", GOOD*2, b"def run(f,g,x): import os", b"def run(f,g,x): return id(f)",
                b"def run(f,g,x=()): pass", b"def run(", b"\n"*72 + GOOD):
        assert probes.structural(bad)
    assert {case[0] for case in probes.examples()} == set(p.CASES)
    assert probes.tests(methods.cache) == {}
    for run, issue in ((lambda f, g, xs: [False], "container"),
                       (lambda f, g, xs: (0,), "type"),
                       (lambda f, g, xs: (f(0), f(0)), "budget"),
                       (lambda f, g, xs: (g(3),), "argument"),
                       (lambda f, g, xs: (g(1), g(1)), "budget")):
        assert probes.probe(run, (0,), {0: 1}, {1: False}) == issue
    assert len(p.DEV) == 27 and len(p.CONFIRM) == 72 and not set(p.DEV) & set(p.CONFIRM)
    assert len(list(p.requests("dev"))) == 324 and len(list(p.requests("confirm"))) == 2592
    for job in list(p.requests("dev"))[:12]:
        assert sorted(ex.shuffle(job)) == sorted(list(range(job["raw"])) * (job["n"]//job["raw"]))
        assert p.order(job, p.CODES, "3.13") == p.order(job, p.CODES, "3.15")[::-1]
    for items in (("x", "x", "ab"), (b"z", b"z", b"cd")):
        copies = [ex.fresh(items), ex.fresh(items)]
        ex.separate(items, copies)
        rejects(lambda: ex.separate(items, copies*2))


def app(code):
    def cast(expr, kind):
        return {"int": expr, "str": f"str({expr})", "bytes": f"str({expr}).encode()"}[kind]
    item = cast("(seed % 10000)*100000000 + i*10000 + i%k", p.RAW[code])
    key = cast("int(item) % 10000", p.PREPARED[code])
    return (f"def make(seed, n, k): return tuple({item} for i in range(n))\n"
            f"def prepare(item): return {key}\ndef finish(x): return x\n").encode("ascii")


@contextmanager
def fixture(folder):
    saved = p.HERE, p.POOL, p.PRIOR, p.DEV, p.CONFIRM, p.SIZES
    try:
        p.HERE, p.POOL, p.DEV, p.CONFIRM, p.SIZES = folder, folder/"pool", tuple("AEI"), tuple("JNR"), (16,)
        for name in p.FILES:
            (folder/name).parent.mkdir(exist_ok=True, parents=True)
            (folder/name).write_bytes((saved[0]/name).read_bytes())
        sources = {}
        for c in p.CODES:
            path = p.POOL/"entries"/c/"application.py"
            path.parent.mkdir(parents=True)
            path.write_bytes(app(c))
            sources[c] = p.pin(path)
        pool = p.POOL/"sources.json"
        p.save(pool, dict(applications=sources, entries={c: {"status": "ok"} for c in p.CODES},
                          package={"speedups/first.py": p.pin(folder/"frozen/first.py")}))
        p.PRIOR = p.pin(pool)
        for i, c in enumerate(p.CODES[:14]):
            base = folder/"entries"/c
            review = folder/"reviews"/c/"REVIEW.json"
            base.mkdir(parents=True)
            review.parent.mkdir(parents=True)
            for name in p.SUBMISSION:
                if c != "N" or name != "check.py":
                    (base/name).write_bytes(GOOD)
            record = dict(candidate=c, reviewer=p.CODES[(i+37) % 99], status="pass", concern="",
                          source_sha256=p.digest(GOOD), reasoning="test fixture", idea="direct")
            if c == "I":
                record.update(status="reject", concern="test")
            if c == "J":
                record["reviewer"] = c
            if c == "K":
                record["source_sha256"] = "0"*64
            if c != "M":
                review.write_bytes(b"{}" if c == "L" else p.wire(record))
        driver.main(["--freeze", "--reject", "H=fixture"])
        yield folder/"entries"
    finally:
        p.HERE, p.POOL, p.PRIOR, p.DEV, p.CONFIRM, p.SIZES = saved


def synthetic(lock, entries, checks, choice):
    panel = ex.register(lock, checks, choice)
    name = panel["stage"]
    p.save(p.HERE/(name+"jobs.json"), panel)
    data = []
    for r in checks:
        env = r["runtime"]
        record = ex.collect(lock, entries, checks, choice, panel, env, count(10, 5).__next__, False)
        assert all(set(row["ns"]) == {5} for row in record["rows"])
        again = ex.collect(lock, entries, checks, choice, panel, env, progress=False)
        assert ex.outcomes(record) == again
        data.append(record)
    if choice is None:
        first = data[0]["rows"][0]
        first["ns"][first["order"].index("A")] = [5, "wrong"]
    for tag, record in zip(("313", "315"), data):
        p.save(p.HERE/(name+tag+".json"), record)
    rows, complete, _ = p.pair(data, lock, checks, choice, panel)
    assert tables.strongest(rows, 0) == "Direct"
    assert tables.metrics(rows, 0, "B", "Floor")[4] == f"0/{len(rows)}/0"
    assert complete[0] == "B"
    for key, value in (("ns", [True] * len(data[0]["rows"][0]["order"])), ("order", []), ("job", "bad")):
        bad = deepcopy(data)
        bad[0]["rows"][0][key] = value
        rejects(lambda: p.pair(bad, lock, checks, choice, panel))
    return data, panel


def exercise(entries):
    lock = p.locked(entries)
    assert [p.excluded(lock, c) for c in "HIJKLMNO"] == [
        "operator exclusion", "review rejected", "reviewer mismatch", "source mismatch",
        "malformed review", "missing review", "missing check.py", "missing candidate.py"]
    assert probes.inspect(entries/"A"/"candidate.py", p.digest(GOOD)) == "ok"
    checks = []
    for version in p.BUILDS:
        env = dict(python=version+".0", os="Darwin", machine="arm64", hash_seed=p.HASH_SEED)
        checks.append(dict(stage="probes", runtime=env, source=p.mark(lock),
                           slots={c: p.excluded(lock, c) or "ok" for c in p.CODES}))
        p.save(p.HERE/("probes"+version.replace(".", "")+".json"), checks[-1])
    assert p.eligible(lock, checks) == tuple("ABCDEFG")
    synthetic(lock, entries, checks, None)
    driver.main(["--select"])
    choice = p.selected(lock, checks)
    assert choice["picks"] == list("BCDEF")
    data, panel = synthetic(lock, entries, checks, choice)
    driver.main(["--verify", *(str(f) for f in sorted(p.HERE.glob("*.json")) if f.name != "sources.json")])
    for opts, dest in ((["--development"], "dev.md"), ([], "confirm.md"), (["--jobs", "B"], "jobs.md")):
        path = str(p.HERE/dest)
        tables.main(opts + ["--out", path])
        tables.main(opts + ["--check", path])
    first = data[0]["rows"][0]
    first["ns"][first["order"].index("B")] = "import"
    assert "Primary outcome unavailable" in "\n".join(tables.report(lock, checks, choice, data, panel, False))
    (entries/"A"/"check.py").write_bytes(b"changed")
    rejects(lambda: p.locked(entries))
    raw = p.HERE/"selection.json"
    rejects(lambda: p.save(raw, choice))
    raw.write_bytes(raw.read_bytes()+b" ")
    rejects(lambda: p.read(raw))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    basic()
    with TemporaryDirectory() as root, redirect_stdout(StringIO()), fixture(Path(root)) as entries:
        exercise(entries)
    print("Synthetic review, admission, first calls, ranking, replay and verification checks passed.")
