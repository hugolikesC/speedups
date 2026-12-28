"""One real local build and synthetic end-to-end controls with a fake clock."""
from collections import Counter
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
from shutil import copy2, copytree
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables
from driver import e, o, s, t


PROGRAM = """
def label():
    return family + " fixture"

def k():
    return 3

def score(item, read=None):
    return item if read is None else item + read("a" if item % 2 else "b")

def post(x):
    return x % 1237

def cases(seed):
    initial = () if family == "PLAIN" else (("a", 4), ("b", 7))
    shared = tuple(seed + i%23 for i in range(128))
    def edit(i):
        return (("a", i),) if i % 3 == 1 and initial else ()
    def noisy(i):
        return tuple(range(seed+i*640, seed+(i+1)*640))
    return dict(ordinary=(initial, tuple((edit(i), shared) for i in range(8))),
                adverse=(initial, tuple((edit(i), noisy(i)) for i in range(8))))

def special(payload):
    initial, frames = payload
    state = dict(initial)
    read = state.__getitem__ if state else None
    answers = []
    for changes, items in frames:
        state.update(changes)
        values = tuple(post(score(x, read)) for x in items)
        if family == "RANK":
            values = tuple(sorted(range(len(items)), key=values.__getitem__, reverse=True)[:k()])
        answers.append(values)
    return tuple(answers)
"""


def rejected(fn, *args):
    try:
        fn(*args)
    except (o.Invalid, FileExistsError, SystemExit):
        return
    raise AssertionError("accepted invalid evidence")


def design():
    for code in o.CODES:
        for seed in t.SEEDS:
            for kind in o.KINDS:
                warm, *rows = t.schedule(code, seed, kind)
                assert Counter(warm) == Counter(t.METHODS)
                assert all(Counter(column) == Counter(t.METHODS) for column in zip(*rows))
                assert Counter(p for row in rows for p in zip(row, row[1:])) == Counter(
                    permutations(t.METHODS, 2))
    order = t.schedule("A", t.SEEDS[0], "ordinary")
    ns = [[(i or 1000) * (1 + t.METHODS.index(m)) for m in row] for i, row in enumerate(order)]
    assert tables.medians(dict(order=order, ns=ns)) == {m: 11*i for i, m in enumerate(t.METHODS, 1)}
    costs = {("A", v, seed, traffic): dict.fromkeys(t.METHODS, 8 if traffic == "ordinary" else 2)
             for v in tables.BUILDS for seed in t.SEEDS for traffic in o.KINDS}
    for row in costs.values():
        row["Native"] = 4
    result = tables.decisions(costs, "A", "Native", "Best")
    assert [result[g] for g in tables.GATES] == [True, True, True, False]
    costs["A", "3.15", t.SEEDS[0], "ordinary"]["Integrated"] = 4
    assert not tables.decisions(costs, "A", "Native", "Best")["Ordinary"]


def fake_sources(base):
    for name in s.SOURCES:
        (base/name).write_text("# synthetic parent lock\n", encoding="ascii")
    for code in ("A", "B", "C", "D", "CU"):
        source = f"family = {o.FAMILY[code]!r}\n" + PROGRAM
        if code == "D":
            source += "\ndef cases(seed): return {}\n"
        if code == "CU":
            source = source.replace("answers.append(values)", "answers.append((False, *values[1:]))")
        (base/code).mkdir()
        (base/code/"workload.py").write_text(source, encoding="ascii")
    s.save(base/"sources.json", s.manifest(base))


def damage(path, admitted):
    for which in ("timer", "schedule", "identity", "counter", "setup", "type", "rounds"):
        data = s.read(path)
        block = data["blocks"][0]
        job = next(iter(block["entries"]["A"]["jobs"].values()))
        if which == "timer":
            job["ns"][0][0] = 0
        if which == "schedule":
            job["order"][1].reverse()
        if which == "identity":
            job["info"]["input"] = "0"*64
        if which == "counter":
            job["work"]["Native0"]["downstream"] -= 1
        if which == "setup":
            block["setup"]["size"] = -1
        if which == "type":
            job["ns"][1][0] = True
        if which == "rounds":
            job["ns"].pop()
        rejected(e.validate, data, admitted)


def experiment(base, configs):
    fake_sources(base)
    with patch.object(s, "load", side_effect=AssertionError("freeze executed an application")):
        d.main(["--freeze"])
        rejected(d.main, ["--freeze"])
    d.main(["--admit"])
    d.main(["--admit"])
    frozen = t.locked()
    admitted = e.registration(frozen)
    assert admitted["entries"]["D"]["stage"] == "generate"
    assert admitted["entries"]["CU"]["status"] == "eligible"
    # A runner that returns the correct values but quietly claims no callbacks.
    def undercount(score, post, initial, k):
        stats = SimpleNamespace(inputs=2, evaluations=0, downstream=0, strategy="reuse")
        return SimpleNamespace(backend="python", stats=stats,
                               apply=lambda items, _: tuple(map(post, map(score, items))))
    fake = SimpleNamespace(integers=undercount)
    app = SimpleNamespace(score=abs, post=abs)
    rejected(t.telemetry, fake, "Portable", app, "PLAIN", ((), (((), (1, 2)),)), True)
    d.main(["--check", "A"])
    rejected(d.main, ["--check", "CU"])
    joined = []
    for tag in tables.BUILDS:
        env = dict(python=tag+".0", machine="arm64", os="Darwin", hash_seed=s.HASH_SEED)
        chunks = []
        with patch.object(d, "runtime", return_value=env):
            for part in range(1, t.PARTS+1):
                path = base/f"{tag}-{part}.json"
                d.main(["--measure", "--batch", str(part), "--out", str(path)])
                chunks.append(str(path))
        damage(Path(chunks[0]), admitted)
        target = str(base/f"{tag}.json")
        rejected(d.main, ["--join", chunks[0], *chunks[:-1], "--out", target])
        d.main(["--join", *reversed(chunks), "--out", target])
        rejected(d.main, ["--join", *chunks, "--out", target])
        joined.append(target)
    d.main(["--verify", *joined])
    with patch.object(d, "perf_counter_ns", side_effect=AssertionError("clock during replay")):
        d.main(["--replay", *joined])
    paths = list(map(Path, joined))
    report = tables.render(paths)
    assert "3 of 99" in report and "Special pass 0 answer frame 0" in report, report[:1000]
    assert "Cross-build" not in report and report == tables.render(paths)
    records = list(map(s.read, paths))
    _, costs, good, _ = tables.pair(records)
    assert good == ["A", "B", "C"] and len(costs) == 24
    assert all(set(row.values()) == {34} for row in costs.values())
    edited = deepcopy(records)
    job = next(iter(e.flatten(edited[0])["A"]["jobs"].values()))
    job["work"]["Native"]["trace"] = "0"*64
    assert tables.pair(edited)[2] == ["B", "C"]
    rejected(d.replay, edited[0], frozen, admitted, configs)
    rejected(e.validate, edited[0], admitted)
    paths[0].write_bytes(paths[0].read_bytes() + b" ")
    rejected(s.read, paths[0])
    for path in (base/"A"/"workload.py", t.HERE/"frozen"/"speedups"/"fused.c"):
        original = path.read_bytes()
        path.write_bytes(original+b" ")
        rejected(t.locked)
        path.write_bytes(original)


def main():
    if not __debug__ or not sys.dont_write_bytecode:
        raise SystemExit("use Python -B without -O")
    design()
    tick = count(0, 17).__next__
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        here = base/"integers"
        copytree(t.HERE/"frozen", here/"frozen")
        for name in t.SOURCES:
            copy2(t.HERE/name, here/name)
        trace = StringIO()
        with patch.object(s, "HERE", base), patch.object(t, "HERE", here), t.engines(tick) as config:
            with patch.object(t, "engines", lambda *a: nullcontext(config)), patch.object(
                    d, "perf_counter_ns", tick), redirect_stdout(trace), redirect_stderr(trace):
                experiment(base, config[0])
    print("Synthetic programs, native build, schedules, exact work, mock records and replay passed.")


if __name__ == "__main__":
    main()
