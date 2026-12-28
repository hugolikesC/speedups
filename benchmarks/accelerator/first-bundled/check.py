"""Synthetic exercises for the schedule, calls, evidence reader and arithmetic."""
from base64 import urlsafe_b64encode
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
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
    raise AssertionError("invalid evidence was accepted")


def schedule():
    for code in p.CODES:
        for slot in range(12):
            neighbors = Counter()
            for build in p.BUILDS:
                orders = [p.order(code, job, build) for job in p.JOBS[slot::12]]
                need(all(set(column) == set(p.METHODS) for column in zip(*orders)), "position")
                for order in orders:
                    neighbors.update(zip(order, order[1:]))
            need(len(neighbors) == 20 and set(neighbors.values()) == {2}, "neighbors")
    for n in p.SIZES:
        a, b, c, d = s.layouts("B", p.SEEDS[-1], n)
        need(set(Counter(a).values()) == {min(n, 16)} and len(set(b)) == n and
             c[n//2:] + c[:n//2] == d and len(set(c[n//2:])) == n//2 and
             len(set(c[:n//2])) == max(1, n//32) and not set(c[:n//2]).intersection(c[n//2:]),
             "distribution")


def calls():
    for item in ("cache", "Č", "tiny", b"abc", b"a", 1000):
        items = (item,)*8
        copies = [s.fresh(items) for _ in p.METHODS]
        need(all(x == items for x in copies), "copy changed data")
        s.separate(items, copies)
        rejects(lambda: s.separate(items, copies[:1]*2))
    rejects(lambda: s.separate(("large",)*2, [tuple(["large"]*2)]))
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
    app = s.image("convert = len\ndef fast(items): return tuple(map(convert, items))", "app")
    controls = s.image("def direct(f, items): return tuple(map(f, items))\nkeys = direct", "controls")
    first = s.image("def map_once(f, x): return tuple(map(f, x))\nmap_bundled = map_once", "first")
    aux = s.helpers(first, controls)
    items = ("tiny",)*8
    expected = (4,)*8
    job = dict(p.JOBS[0], input=s.fingerprint(items), answer=s.fingerprint(expected))
    sample = s.trial("B", app, package, aux, (items, expected), job, "3.13", tick)
    want = []
    for name, value in zip(sample["order"], sample["ns"]):
        lookup = name in ("Portable", "Bundled")
        want.extend(["clock", "lookup", "clock"] if lookup else ["clock", "clock"])
        need(value == (200 if lookup else 100), "total call")
    need(events == want, "lookup must be inside timer")
    for body, expected_error in (("raise SystemExit", "import"), ("fast = None", "raised"),
                                 ("def fast(x): return (4.0,)*8", "wrong"),
                                 ("def fast(x): return [4]*8", "wrong")):
        actual = s.invoke("Author", s.image(body, "error"), package, aux, s.fresh(items),
                          items, expected, None)
        need(actual == expected_error, "method outcome")
    rejects(lambda: s.invoke("Author", app, package, aux, s.fresh(items), items, expected, lambda: 0))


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
    info = wheels.inspect_wheel(path, "313")
    need(info["sources"]["speedups/first.py"] == p.digest(b"abc"), "source hashes")
    rejects(lambda: wheels.inspect_wheel(path, "315"))
    files["speedups/fused.c"] = b"other"
    pack()
    rejects(lambda: wheels.inspect_wheel(path, "313"))
    files["extra.py"] = b""
    pack()
    rejects(lambda: wheels.inspect_wheel(path, "313"))


def example():
    entries = {code: dict(status="failed", stage="convert") for code in p.CODES}
    for code in "ABC":
        entries[code] = dict(status="ok", label="Example", output="str",
                             jobs=[dict(job, input=p.stamp([code, i]), answer=p.stamp(i))
                                   for i, job in enumerate(p.JOBS)])
    p.validate_registration(entries)
    pin = dict(entries=entries)
    records = []
    for build in p.BUILDS:
        version = build.replace(".", "")
        host = dict(os="Darwin", machine="arm64", python=build+".1", hash_seed=p.HASH_SEED)
        artifact = dict(filename=f"speedups_lab-1.0.0-cp{version}-cp{version}-macosx_11_0_arm64.whl",
                        sha256=p.stamp(version), extension=p.stamp("binary"), package=p.PACKAGE)
        observations = {code: dict(status="skipped") for code in p.CODES}
        for code in "ABC":
            rows = []
            for i, job in enumerate(entries[code]["jobs"]):
                order = p.order(code, job, build)
                ns = dict(Direct=200, Keys=60, Author=100, Portable=100, Bundled=100)
                rows.append(dict(input=job["input"], answer=job["answer"], order=order,
                                 ns=[ns[name] for name in order]))
            observations[code] = dict(status="checked", rows=rows)
        records.append(dict(format=p.FORMAT, source=p.stamp(pin), runtime=host, wheel=artifact,
                            entries=observations))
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
    row["answer"] = p.stamp("changed")
    rejects(lambda: p.validate(changed, pin))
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
    need(p.read(path) == prior, "record round trip")
    rejects(lambda: p.write(path, prior))
    path.write_bytes(path.read_bytes() + b"\n")
    rejects(lambda: p.read(path))
    text = "\n".join(tables.report(records, pin))
    need("180 | 36000 | 18000 | 2.00000 | 180/0/0 | 7200 | 3600 | 2.00000 | 36/0/0" in text
         and "0/0/180" in text and "0/180/0" in text, "paired sums and medians")
    need("60 | 100 | 40 | 1.66667" in text and "Best" in text, "losses")
    need("Direct" in "\n".join(tables.report(records, pin, "A")), "raw detail")
    losses = list(tables.lost([("A", 1, dict(Direct=3, Bundled=12)),
                               ("B", 2, dict(Direct=1200, Bundled=1500))], "Direct"))
    need([r[1] for r in losses] == ["A", "B"], "relative and absolute losses")


if __name__ == "__main__":
    schedule()
    calls()
    with TemporaryDirectory() as directory:
        wheel(Path(directory))
        evidence(Path(directory))
    print("Synthetic checks passed without clocks")
