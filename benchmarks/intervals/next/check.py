"""Independent small fixtures and synthetic timestamps. No enrolled sources are opened."""
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from fractions import Fraction
from io import StringIO
from itertools import count, permutations
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial
import extra
import tables
from trial import q, t, bulk, e

GOOD = "def make(base, *args, **kw):\n    return base(*args, **kw)\n"


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, TypeError, KeyError, FileNotFoundError):
        return
    raise AssertionError("missing rejection")


def fixtures():
    samples = (
        (((3, 3, 4, 1), 2), [(), ((2, 0),)]),
        ((((1, 0), (0, 1)), ((-3, 5), (2, -1))), [(1, ((0, 4),)), (0, ((1, 13), (0, 0)))]),
        ((1, 2, -3, -3), [((0, 0), (0, 4)), ((1, 3),)])
    )
    for group, sample in zip(q.training.FAMILIES, samples, strict=True):
        for profile in q.training.PROFILES:
            yield group, profile, sample, q.training.reference(group, sample)


def small_extras():
    rng = Random(1)
    values = tuple(rng.randrange(-3, 4) for _ in range(259))
    ledger = values, [
        (((1, 2), (1, -5)), ((0, 0), (0, 259), (3, 245))),
        ((), ((5, 5), (189, 259), (0, 259))),
        (((258, 3),), ((0, 258), (64, 223))),
    ]
    spec = tuple(tuple((rng.randrange(13), rng.randrange(5), rng.randrange(-12, 12))
                       for _ in range(13)) for _ in range(35))
    calls = []
    for i in range(13):
        commands = [(0, 7, n) for n in (1, 0, 10, 11, 17, 37, 521)]
        commands.extend(((1, 0, 35), (1, 35, 0), (0, 0, 12)))
        calls.append((((7, spec[i]), (7, spec[12-i])), i, 451, tuple(commands)))
    for i in range(6):
        yield "ledger", str(i), ledger
        yield "affine", str(i), (spec, calls)


def mock_originals(version, selected):
    def samples():
        good = q.adapted(q.Base)
        test = q.adapted(selected or q.Base)
        for family, profile, sample, expected in fixtures():
            if profile != "short":
                continue
            info, stamps = q.evidence(sample, expected)
            for j in range(22):
                methods = {m: (test if m == "Selected" else good)[family] for m in trial.PANEL}
                yield f"{family}/{j}", info, sample, stamps, methods
    return dict(mock=version), samples()


def ranking():
    t.need(len(q.CODES) == 99 and q.CODES[-1] == "CU", "assignment count")
    # B has the largest pooled improvement but the weakest minimum.
    times = dict(Generic=(12, 12, 12), A=(6, 6, 6), B=(11, 1, 1),
                 Z=(6, 4, 3), AA=(6, 3, 4))
    record = dict(methods=list(times), cases={})
    for i, g in enumerate(q.training.FAMILIES):
        for label in q.training.PROFILES:
            record["cases"][g + "/" + label] = dict(
                ns={m: [[v[i], 1]]*4 for m, v in times.items()})
    order, scores = q.rank(record)
    t.need(order == ["Z", "AA", "A", "B"] and min(scores["B"].values()) == Fraction(12, 11)**3,
           "maximin, pooled and assignment tie rules")
    for row in record["cases"].values():
        row["ns"]["Z"] = [[2**56+1, 1]]*4
        row["ns"]["AA"] = [[2**56, 1]]*4
    t.need(q.rank(record)[0][-2:] == ["AA", "Z"], "exact comparison")
    orders = trial.order("fixture", trial.PANEL, "test")[1:]
    for col in zip(*orders, strict=True):
        t.need(Counter(col) == Counter({m: 2 for m in trial.PANEL}), "balanced positions")
    pairs = Counter(pair for order in orders for pair in zip(order, order[1:]))
    t.need(pairs == Counter({x: 2 for x in permutations(trial.PANEL, 2)}), "balanced neighbors")


def lifetime():
    events = []

    class Probe:
        def __init__(self, spec):
            events.append("build")

        def apply(self, request):
            events.append("reply")
            return ()

        def __del__(self):
            events.append("release")

    def tick():
        events.append("tick")
        return len(events)

    with patch.object(bulk, "perf_counter_ns", tick):
        costs, answers = bulk.timed(Probe, (), [(), ()])
    t.need(events == ["tick", "build", "reply", "tick", "reply", "release", "tick"]
           and costs == [6, 3] and answers == [(), ()], "constructor and release timing")


def audit(folder):
    base = folder / "held"
    for code, source in (("A", GOOD), ("B", GOOD), ("C", "def make(*a, **kw): return None"),
                         ("D", "raise ValueError()"), ("E", "raise AssertionError()")):
        path = base / code
        path.mkdir(parents=True)
        (path / "candidate.py").write_text(source, encoding="ascii")
    reasons = folder / "reason.json"
    t.save(reasons, {"E": "outside | scope"})

    def invoke(*args):
        with patch.object(sys, "argv", ["trial.py", "--held-directory", str(base), *map(str, args)]):
            trial.main()

    def record(version, path, stage):
        env = dict(python=version + ".0", machine="Synthetic", os="Mock", hash_seed=t.HASH_SEED)
        ticks = count(1)
        with patch.object(bulk, "perf_counter_ns", lambda: next(ticks)), \
             patch.object(e, "platform_info", return_value=env):
            invoke("--measure", stage, "--out", path)
        calls = 9*3*5 if stage == "development" else 78*5*11
        t.need(next(ticks) == 3*calls+1, "complete job measurements")

    with patch.object(trial, "panel", side_effect=AssertionError("early transfer access")):
        invoke("--freeze", "--failures", reasons)
        invoke("--check", "development")
        frozen, checked = trial.inputs()
        statuses = Counter(v["status"] for v in checked["slots"].values())
        t.need(statuses == dict(eligible=2, rejected=2, excluded=1, missing=94), "status register")
        reject(invoke, "--check", "test")
        dev = folder / "development-313.json"
        record("3.13", dev, "development")
        reject(invoke, "--check", "test")
        invoke("--choose", dev, "--out", folder / "choice.json")
        t.need(trial.locked(base, frozen, checked)["selected"] == "A", "tie resolution")

    plan = t.read(folder / "choice.json")
    altered = deepcopy(e.unseal(plan))
    altered["selected"] = "B"
    (folder / "choice.json").write_bytes(t.wire(e.seal(altered)))
    reject(invoke, "--check", "test")
    (folder / "choice.json").write_bytes(t.wire(plan))
    invoke("--check", "test")
    paths = [dev]
    for version in trial.VERSIONS:
        new = folder / ("test-" + version.replace(".", "") + ".json")
        record(version, new, "test")
        paths.append(new)
    invoke("--verify", *paths)
    invoke("--replay", *paths)
    for error in ("timing", "order", "method", "output", "choice"):
        test = deepcopy(e.unseal(t.read(paths[-1])))
        case = next(iter(test["cases"].values()))
        if error == "timing":
            case["ns"]["Selected"][0][1] = True
        elif error == "order":
            case["order"][1].reverse()
        elif error == "method":
            test["methods"].reverse()
        elif error == "choice":
            test["meta"]["choice"]["selected"] = "B"
        else:
            case["info"]["output"] = "0"*64
        reject(trial.verify, e.seal(test), base, frozen, checked)
    roster, pick, train, paired = tables.records(base)
    output = StringIO()
    with redirect_stdout(output):
        tables.selection(roster, pick, train)
        tables.transfer(paired)
    text = output.getvalue()
    t.need("2/99" in text and "outside &#124; scope" in text and "affine/5" in text,
           "screen and transfer report")
    (base / "A" / "candidate.py").write_text(GOOD + "\n", encoding="ascii")
    reject(q.unchanged, base, frozen)
    return t.fingerprint(pick)


if __name__ == "__main__":
    lifetime()
    ranking()
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        with patch.object(trial, "HERE", folder), patch.object(tables, "HERE", folder), \
             patch.object(q.training, "streams", fixtures), patch.object(extra, "streams", small_extras), \
             patch.object(trial, "original_panel", mock_originals), \
             patch.object(bulk, "perf_counter_ns", side_effect=AssertionError("real clock")), \
             redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            result = audit(folder)
    print("Temporary candidate, opaque, adapter, ranking, transfer and reporting checks passed", result)
