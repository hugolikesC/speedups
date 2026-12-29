"""Synthetic checks of entry admission, isolation, scheduling and report arithmetic."""
from base64 import urlsafe_b64encode
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need
import study as s
import tables
import wheels


def rejects(fn):
    try:
        fn()
    except (FileExistsError, ValueError):
        return
    raise AssertionError("invalid evidence accepted")


def schedule():
    counts = Counter((p.RAW[c], p.PREPARED[c]) for c in p.CODES)
    need(len(counts) == 9 and set(counts.values()) == {11} and p.CODES[-1] == "CU", "types")
    need(len(p.JOBS) == 30 and sum(j["n"] == j["k"] for j in p.JOBS) == 15, "matched shapes")
    for code in p.CODES:
        for slot in range(6):
            neighbors = Counter()
            for build in p.BUILDS:
                orders = [p.order(code, job, build) for job in p.JOBS[slot::6]]
                need(all(set(column) == set(p.METHODS) for column in zip(*orders)), "position")
                for order in orders:
                    neighbors.update(zip(order, order[1:]))
            need(len(neighbors) == 20 and set(neighbors.values()) == {2}, "neighbors")
    for job in p.JOBS:
        layout = s.indices("A", job)
        need(sorted(layout) == list(range(job["n"])) and layout == s.indices("A", job)
             and layout != s.indices("CU", job), "permutation")


def inputs(root):
    body = b"""
def label(): return "Synthetic"
def make(seed, n, k):
    return tuple((seed % 100003) * 16777216 + (i % k) * 4096 + i for i in range(n))
def prepare(x): return x // 4096
def finish(x): return x + 1
def fast(items): return tuple(map(finish, map(prepare, items)))
"""
    with patch.object(p, "HERE", root):
        path = p.application("A")
        path.parent.mkdir(parents=True)
        path.write_bytes(body)
        suite = p.suite()
        outcome, _, cases = s.prepare("A", suite)
        need(outcome["status"] == "ok" and len(cases) == len(p.JOBS), "synthetic admission")
        for registered, (raw, answers) in zip(outcome["jobs"], cases, strict=True):
            keys = tuple(v//4096 for v in raw)
            need(len(set(keys)) == registered["k"] and len(set(raw)) == registered["n"]
                 and answers == tuple(v+1 for v in keys)
                 and registered["prepared"] == s.fingerprint(keys), "shuffled replies")
        need(s.prepare("B", suite)[0] == {"status": "missing"}, "absent slot")
        for before, after, stage in [(b"+ i for", b"+ 0 for", "generate"),
                                    (b"x // 4096", b"x", "prepare"),
                                    (b"return x + 1", b"return True", "finish"),
                                    (b"return x + 1", rb"return b'\x00'", "finish")]:
            path.write_bytes(body.replace(before, after))
            status = s.prepare("A", p.suite())[0]
            need(status == {"status": "failed", "stage": stage}, "bad fixture outcome")


def calls():
    for items in (tuple(chr(i) for i in range(32, 127)), tuple(bytes([i]) for i in range(32, 127)),
                  ("fresh",)*8, (b"fresh",)*8, (1001,)*8):
        # Use every original as a dictionary key before recreating the inputs.
        dict.fromkeys(items)
        copies = [s.fresh(items) for _ in p.METHODS]
        s.separate(items, copies)
        need(all(x == items for x in copies), "copy changed data")
        rejects(lambda: s.separate(items, copies[:1]*2))
    rejects(lambda: s.separate(("a",), [tuple(["a"])]))
    rejects(lambda: s.separate((b"one",), [tuple([b"one"])]))
    events = []

    class Package:
        def __getattribute__(self, name):
            if name == "first":
                events.append("lookup")
            return object.__getattribute__(self, name)

    def tick():
        events.append("clock")
        return len(events)*100

    package = Package()
    app = s.image("prepare=len\nfinish=int\ndef fast(items): return tuple(map(len, items))", "app")
    controls = s.image((p.HERE / "controls.py").read_bytes(), "controls")
    first = s.image("def map_stages(f,g,x): return tuple(map(g,map(f,x)))\n"
                    "map_stages_bundled = map_stages", "first")
    aux = s.helpers(first, controls)
    items, expected = ("tiny",)*8, (4,)*8
    job = dict(p.JOBS[0], input=s.fingerprint(items), prepared=s.fingerprint(expected),
               answer=s.fingerprint(expected))
    sample = s.trial("B", app, package, aux, (items, expected), job, "3.13", tick)
    want = []
    for name, value in zip(sample["order"], sample["ns"]):
        lookup = name in ("Portable", "Bundled")
        want.extend(["clock", "lookup", "clock"] if lookup else ["clock", "clock"])
        need(value == (200 if lookup else 100), "total call")
    need(events == want, "lookup outside interval")
    for body, error in (("raise SystemExit", "import"), ("fast = None", "raised"),
                        ("def fast(x): return (4.0,)*8", "wrong"),
                        ("def fast(x): return [4]*8", "wrong")):
        actual = s.invoke("Author", s.image(body, "error"), package, aux, s.fresh(items),
                          items, expected, None)
        need(actual == error, "method outcome")
    rejects(lambda: s.invoke("Author", app, package, aux, s.fresh(items), items, expected, lambda: 0))
    state = s.image("seen=0\ndef fast(x):\n global seen\n seen+=1\n return (seen+3,)*len(x)", "app")
    for _ in range(2):
        need(s.invoke("Author", state, SimpleNamespace(), aux, s.fresh(items), items,
                      expected, None) == 1, "reused state")


def wheel(root):
    info = "speedups_lab-1.2.3.dist-info/"
    tag = "cp313-cp313-macosx_11_0_arm64"
    files = {"speedups/first.py": b"abc", "speedups/accelerator.py": b"p",
             "speedups/fused.c": b"c", "speedups/__init__.py": b"",
             "speedups/_fused.cpython-313-darwin.so": b"never executed",
             info+"WHEEL": ("Root-Is-Purelib: false\nTag: " + tag + "\n").encode(),
             info+"METADATA": b"Name: speedups-lab\nVersion: 1.2.3\n",
             info+"top_level.txt": b"speedups"}
    name = info + "RECORD"
    rows = [f"{k},sha256={urlsafe_b64encode(sha256(v).digest()).decode().rstrip('=')},{len(v)}"
            for k, v in files.items()]
    files[name] = "\n".join([*rows, name+",,"]).encode("ascii")
    path = root / ("speedups_lab-1.2.3-" + tag + ".whl")

    def pack():
        with ZipFile(path, "w") as archive:
            for key, data in files.items():
                archive.writestr(key, data)

    pack()
    identity = wheels.inspect_wheel(path, "313")
    need(identity["sources"]["speedups/first.py"] == p.digest(b"abc"), "source hashes")
    rejects(lambda: wheels.inspect_wheel(path, "315"))
    files["speedups/fused.c"] = b"other"
    pack()
    rejects(lambda: wheels.inspect_wheel(path, "313"))
    files["extra.py"] = b""
    pack()
    rejects(lambda: wheels.inspect_wheel(path, "313"))


def example():
    entries = {code: dict(status="missing") for code in p.CODES}
    files = {code: None for code in p.CODES}
    for code in "ABC":
        files[code] = p.stamp(code)
        entries[code] = dict(status="ok", label="Example", output="str",
                             jobs=[dict(job, input=p.stamp([code, i]), prepared=p.stamp(["k", i]),
                                        answer=p.stamp(i)) for i, job in enumerate(p.JOBS)])
    p.validate_registration(entries, files)
    artifacts = {}
    for build in p.BUILDS:
        v = build.replace(".", "")
        artifacts[build] = dict(filename=f"speedups_lab-1.0.0-cp{v}-cp{v}-macosx_11_0_arm64.whl",
                                version="1.0.0", sha256=p.stamp(v), extension_sha256=p.stamp("so"),
                                extension=f"speedups/_fused.cpython-{v}-darwin.so")
    package = {f"speedups/{n}": p.stamp(n) for n in ("__init__.py", "first.py", "fused.c")}
    p.validate_sources("a"*40, package, artifacts)
    pin = dict(entries=entries, wheels=artifacts)
    records = []
    for build in p.BUILDS:
        host = dict(os="Darwin", machine="arm64", python=build+".1", hash_seed=p.HASH_SEED)
        observations = {code: dict(status="skipped") for code in p.CODES}
        for code in "ABC":
            rows = []
            for job in entries[code]["jobs"]:
                order = p.order(code, job, build)
                ns = dict(Direct=200, Keys=60, Author=100, Portable=250, Bundled=100)
                rows.append(dict({k: job[k] for k in p.IDENTITY}, order=order,
                                 ns=[ns[name] for name in order]))
            observations[code] = dict(status="checked", rows=rows)
        records.append(dict(format=p.FORMAT, source=p.stamp(pin), runtime=host,
                            wheel=artifacts[build], entries=observations))
    return pin, records


def evidence(root):
    pin, records = example()
    kept, failed = p.pair(records, pin)
    need(kept == list("ABC") and len(failed) == 96, "exclusions")
    rejects(lambda: p.pair(records[::-1], pin))
    prior = records[0]
    changed = deepcopy(prior)
    row = changed["entries"]["A"]["rows"][0]
    for value in (True, 0, -1, 1.5, 2**63, "untimed", None):
        row["ns"][0] = value
        rejects(lambda: p.validate(changed, pin))
    row["ns"][0] = "raised"
    kept, failed = p.pair([changed, records[1]], pin)
    need(kept == list("BC") and "raised" in failed["A"][0], "failed call")
    row["order"].reverse()
    rejects(lambda: p.validate(changed, pin))
    row["order"].reverse()
    for field in p.IDENTITY:
        bad = deepcopy(prior)
        bad["entries"]["A"]["rows"][0][field] = p.stamp("changed")
        rejects(lambda: p.validate(bad, pin))
    bad = deepcopy(prior)
    bad["wheel"]["extension_sha256"] = "a"*64
    rejects(lambda: p.validate(bad, pin))
    replay = deepcopy(prior["entries"])
    for entry in replay.values():
        for sample in entry.get("rows", ()):
            sample["ns"] = [1]*5
    s.replay(prior, replay)
    replay["A"]["rows"][0]["ns"][0] = "wrong"
    rejects(lambda: s.replay(prior, replay))
    path = root / "example.json"
    with redirect_stdout(StringIO()):
        p.write(path, prior)
    need(p.read(path) == prior, "round trip")
    rejects(lambda: p.write(path, prior))
    path.write_bytes(path.read_bytes() + b"\n")
    rejects(lambda: p.read(path))
    text = "\n".join(tables.report(records, pin))
    need("Bundled | Direct | 90 | 18000 | 9000 | 2.00000 | 90/0/0" in text
         and "Portable | Direct | 90 | 18000 | 22500 | 0.80000 | 0/0/90" in text
         and "Bundled | Direct | 18 | 3600 | 1800 | 2.00000 | 18/0/0" in text
         and "0/90/0" in text and "0/0/90" in text, "paired sums and medians")
    need("60 | 100 | 40 | 1.66667" in text and "Best" in text, "losses")
    need("Direct" in "\n".join(tables.report(records, pin, "A")), "raw detail")
    losses = list(tables.lost([("A", 1, dict(Direct=3, Bundled=12)),
                               ("B", 2, dict(Direct=1200, Bundled=1500))], "Direct", "Bundled"))
    need([r[1] for r in losses] == ["A", "B"], "relative and absolute losses")


if __name__ == "__main__":
    schedule()
    calls()
    with TemporaryDirectory() as directory:
        root = Path(directory)
        wheel(root)
        inputs(root)
        evidence(root)
    print("Synthetic checks passed without clocks")
