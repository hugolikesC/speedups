"""Synthetic smoke tests only. No real application, candidate, record or clock."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from itertools import count
from io import StringIO
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import records as r
import samples as s
import tables
import trial as t

FACTORY = r'''
from collections import Counter
import re
def make(vocab, k):
    def score(doc):
        counts = Counter(re.findall(rb"\b[A-Za-z_]\w*\b", doc))
        return tuple(sorted(range(len(vocab)), key=lambda i: (-counts[vocab[i]], i))[:k])
    return score
direct = split = package = make
'''

STREAM = '''
def label():
    return "fixture-a"
def cases(seed):
    v = tuple(b"t%d" % i for i in range(16))
    def sample(j):
        return v, 5, tuple(v[i % 16]+b"!"*3000+b" %d" % (seed+j) for i in range(20))
    return {"ordinary":sample(0), "adverse":sample(1)}
'''


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, FileNotFoundError):
        return
    raise AssertionError("expected rejection")


def logic():
    assert len(r.ENTRIES) == 33 and r.ENTRIES[-1] == "AG"
    assert len(r.STREAMS) == 66 and (r.STREAMS[0], r.STREAMS[-1]) == ("AH", "CU")
    for n in (3, 4, 5):
        methods = list("ABCDE"[:n])
        _, *rows = r.orders("test", "row", methods)
        pairs = Counter(pair for row in rows for pair in zip(row, row[1:]))
        assert len(pairs) == n * (n - 1) and set(pairs.values()) == {2}
        assert all(Counter(col) == Counter(methods * 2) for col in zip(*rows))
    v = (b"z", b"a", b"aa", b"Z")
    d = (b"a 9a aa\xffZ", b"z\x80z", b"")
    assert s.reference((v, 4, d)) == ((1, 2, 3, 0), (0, 1, 2, 3), (0, 1, 2, 3))
    for wrong in ((True,), [1], (1.0,), (1, 2)):
        reject(s.verify_reply, wrong, (1,))
    for wrong in (((b"_", b"_"), 1, d), (v, True, d), (v, 2, [b"a"]), ((b"4",), 1, d)):
        reject(s.check_input, wrong, False)
    assert r.median2([1, 9, 7, 2]) == 9


def fixture(root, here):
    def put(path, code):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(code, encoding="utf-8")

    for p in r.PINS:
        if p.startswith("../"):
            put(here / p, "# fixture\n")
        else:
            shutil.copyfile(Path(__file__).with_name(p), here / p)
    for name in ("controls", "incremental"):
        put(here.parent / (name + ".py"), FACTORY)
    put(here / r.HISTORY, 'def snapshots(): return (b"one two three four five six _ a", b"")\n')
    for name in ("A", "B"):
        text = FACTORY
        if name == "A":
            text = text.replace("        counts =", '        if b"panic" in doc: return ()\n        counts =')
        put(here / "entries" / name / "candidate.py", text)
    put(here / "entries/C/candidate.py", "def make(v,k): return lambda doc: (False,)*k")
    put(here / "streams/AH/workload.py", STREAM)
    put(here / "streams/AI/workload.py", STREAM.replace("range(16)", "range(15)"))
    put(here / "streams/AS/workload.py", STREAM.replace('b" %d"', 'b" panic %d"'))
    return {key: r.filehash(root / key) for key in r.FIXED}


def exercise(here):
    def command(*args):
        t.main(list(map(str, args)))

    def read(name):
        return r.load(here / name)

    command("--freeze")
    command("--check", "development")
    audit = read("eligible.json")
    assert "C" in audit["failed"] and len(audit["failed"]) == 31
    reject(command, "--check", "test")
    devpath = here / "development-313.json"
    command("--measure", "development", "--out", devpath)
    selected = here / "choice.json"
    command("--choose", devpath)
    assert read("choice.json")["winner"] == "A"
    # One nanosecond in a single median beats an exact tie after recomputing products.
    near = r.load(devpath)
    for row in near["rows"]["history"]["rounds"][:3]:
        next(item for item in row if item[0] == "A")[2] += 1
    assert t.choose(near, audit)["winner"] == "B"
    saved = selected.read_bytes()
    selected.unlink()
    r.save(selected, dict(t.choose(r.load(devpath), audit), winner="B"))
    reject(command, "--check", "test")
    selected.write_bytes(saved)
    command("--check", "test")
    test = read("checked.json")
    assert set(test["labels"]) == {"AH", "AS"} and "AI" in test["failed"]
    assert len(test["cases"]) == 8 and len(test["errors"]) == 4

    paths = [here / f"part{i}.json" for i in range(1, 7)]
    for i, path in enumerate(paths, 1):
        command("--measure", "test", "--part", i, "--out", path)
    p13, p15 = here / "test-313.json", here / "test-315.json"
    reject(command, "--join", *paths[:-1], paths[0], "--out", p13)
    command("--join", *paths[::-1], "--out", p13)
    with patch.object(r, "runtime", return_value=dict(r.runtime(), python=[3, 15, 0])):
        command("--measure", "test", "--out", p15)
    assert r.load(p13)["rows"] == r.load(p15)["rows"]
    command("--verify", devpath, p13, p15)
    command("--replay", devpath, p13, p15)
    out = StringIO()
    with redirect_stdout(out):
        tables.render(t.parser().parse_args(["--verify", str(p13)]))
    assert "Selected **A**" in out.getvalue() and "2/66" in out.getvalue()

    for kind in range(6):
        data = deepcopy(r.load(p13))
        key = next(iter(data["rows"]))
        row = data["rows"][key]
        if kind == 0:
            row["warm"].reverse()
        elif kind == 1:
            row["rounds"][0][0][1] = True
        elif kind == 2:
            row["rounds"][0][0][2] = 0
        elif kind == 3:
            row["rounds"].pop()
        elif kind == 4:
            del data["rows"][key]
        else:
            data["audit"] = "0" * 64
        reject(t.verify, data, test)
    p13.write_bytes(p13.read_bytes() + b"\n")
    reject(r.load, p13)
    (here / "streams/AH/workload.py").write_text("raise RuntimeError\n")
    reject(command, "--verify", p15)


def main():
    logic()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d).resolve()
        here = root / "benchmarks/general/wordcounts/transfer"
        here.mkdir(parents=True)
        fixed = fixture(root, here)
        env = dict(python=[3, 13, 0], os="test", arch="mock", hashseed=r.HASHSEED)
        with (patch.multiple(r, ROOT=root, HERE=here, FIXED=fixed, runtime=lambda: env),
              patch.object(t, "tick", count(200, 3).__next__), redirect_stdout(StringIO())):
            exercise(here)
    print("OK: synthetic input, selection gate, orders, parts, replay, report and tamper tests")


if __name__ == "__main__":
    main()
