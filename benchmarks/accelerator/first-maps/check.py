"""Use synthetic application functions and artificial clocks. No real timings."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need
import study as s
import tables

EXAMPLE = """
def label():
    return "Synthetic conversion"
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
    except (FileExistsError, ValueError):
        return
    raise AssertionError("bad evidence accepted")


def scheduler():
    for code in p.CODES:
        for build in p.BUILDS:
            for i in range(12):
                orders = [p.order(code, row, build) for row in p.JOBS[i::12]]
                need(all(set(column) == set(p.METHODS) for column in zip(*orders)), "position")
                neighbors = Counter((a, b) for order in orders for a, b in zip(order, order[1:]))
                need(len(neighbors) == 12 and set(neighbors.values()) == {1}, "neighbors")
    for n in p.SIZES:
        a, b, c, d = s.layouts("A", p.SEEDS[1], n)
        need(set(Counter(a).values()) == {16} and len(set(b)) == n and
             c[n//2:]+c[:n//2] == d and len(set(c[n//2:])) == n//2 and
             not set(c[:n//2]).intersection(c[n//2:]), "construction")


def fake(folder):
    for code, item, answer in (("A", "seed+i", "x % 7"), ("B", "str(seed+i)", "x[::-1]"),
                               ("C", "str(seed+i).encode()", "x.upper()")):
        (folder/code).mkdir()
        (folder/code/"application.py").write_text(
            EXAMPLE.replace("ITEM", item).replace("ANSWER", answer), encoding="ascii")
    for code in ("D", "E"):
        (folder/code).mkdir()
        (folder/code/"application.py").write_text("raise SystemExit", encoding="ascii")
    lock = p.manifest(folder, {"D": "example"})
    with redirect_stdout(StringIO()):
        admission = s.admit(lock, folder)
    rows = admission["entries"]
    need([rows[c]["status"] for c in p.CODES[:6]] ==
         ["ok", "ok", "ok", "excluded", "failed", "missing"], "entry status")
    records = []
    for tag in p.BUILDS:
        runtime = dict(python=tag+".2", os="Darwin", machine="arm64", hash_seed=p.HASH_SEED)
        rec = s.collect(lock, folder, admission, runtime, count(2, 100).__next__, progress=False)
        records.append(rec)
    kept, failed = p.pair(records, admission, lock)
    need(kept == list("ABC") and len(failed) == 96, "eligible slots")
    need("0/144/0" in "\n".join(tables.render(records, admission, lock)), "tie report")
    need("Direct" in "\n".join(tables.render(records, admission, lock, "A")), "job details")
    s.replay(records[0], lock, folder, admission)
    return lock, admission, records


def altered(lock, admission, records):
    a, b = records
    rejects(lambda: p.pair((b, a), admission, lock))
    for bad_value in (True, -1, 0, "declined", 1.5):
        changed = deepcopy(a)
        changed["entries"]["A"]["rows"][0]["ns"][0] = bad_value
        rejects(lambda: p.validate(changed, admission))
    changed = deepcopy(a)
    row = changed["entries"]["A"]["rows"][1]
    row["order"].reverse()
    rejects(lambda: p.validate(changed, admission))
    row["order"].reverse()
    row["ns"][0] = "wrong"
    kept, failed = p.pair([changed, b], admission, lock)
    need(kept == list("BC") and "wrong" in failed["A"][0], "failure accounting")
    row["input"] = p.mark("other input")
    rejects(lambda: p.validate(changed, admission))
    changed = deepcopy(admission)
    jobs = changed["entries"]["B"]["jobs"]
    jobs[0]["input"] = jobs[1]["input"]
    rejects(lambda: p.validate_admission(changed, lock))
    need(not s.equal((True,), (1,)) and not s.equal([1], (1,)), "type comparison")
    need(tables.middle([99, 2, 7, 4]) == 11, "twice the median")


def boundaries(lock):
    first, _ = s.helpers(lock)
    with s.module(first, "example") as m:
        for n in (0, 1, 31, 32, 33, 4095, 4096, 4097, 8192):
            values = tuple(range(n//2)) + (-2,)*(n-n//2)
            for batch in (values, values[::-1]):
                need(m.map_once(abs, batch) == tuple(map(abs, batch)), "map boundary")
        need(m.map_once(type, (1,)*64+(True,))[-1] is bool, "mixed batch")
    for items in ((1, 1), ("é", "A"), (b"ab", b"ab")):
        cloned = s.fresh(items)
        need(s.equal(cloned, items) and cloned is not items, "caller copy")


def main():
    scheduler()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        lock, admission, records = fake(folder)
        boundaries(lock)
        altered(lock, admission, records)
        path = folder/"mock.json"
        p.save(path, records[0])
        need(p.read(path) == records[0], "record round trip")
        rejects(lambda: p.save(path, records[0]))
        path.write_bytes(path.read_bytes().replace(b'"checked"', b'"skipped"'))
        rejects(lambda: p.read(path))
        (folder/"C"/"application.py").write_text("pass", encoding="ascii")
        need(p.manifest(folder, lock["rejected"]) != lock, "source drift")
    print("Verified synthetic batches, order, typed results, failures, report and replay.")


if __name__ == "__main__":
    main()
