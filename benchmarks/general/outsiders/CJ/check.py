"""Compare the dock ledger and all submitted editors with a chronological replay."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product

from workloads import cases, label, special


def _require(ok):
    if not ok:
        raise AssertionError("invalid workload")


def _replay(job):
    tag, initial, edits = job
    _require(tag == "text" and type(initial) is str and initial and set(initial) <= set("()."))
    _require(type(edits) is tuple)
    plan = list(initial)
    answers = []
    for i, new in edits:
        _require(type(i) is int and 0 <= i < len(initial) and new in ("(", ")", "."))
        plan[i] = new
        emergency = stock = 0
        for event in plan:
            if event == "(":
                stock += 1
            elif event == ")":
                if stock:
                    stock -= 1
                else:
                    emergency += 1
        answers.append((emergency, stock))
    return tuple(answers)


def _extra():
    yield "text", ".", ()
    for n in range(1, 5):
        for pattern in product("().", repeat=n):
            edits = []
            for i in range(n):
                for ch in "().":
                    edits.extend(((i, ch), (i, pattern[i])))
            yield "text", "".join(pattern), tuple(edits)

    for n in (8, 9, 127, 128, 254, 255, 256, 257, 510, 511):
        positions = sorted({0, n - 1, n // 2, min(254, n - 1), min(255, n - 1)})
        edits = tuple((i, ch) for ch in ").((" for i in positions + positions[::-1])
        for pattern in ("(", ")", ".", ")(..("):
            yield "text", (pattern * n)[:n], edits


def _verify(fn, job, actual, expected):
    if (type(actual) is not tuple or actual != expected or
            any(type(pair) is not tuple or tuple(map(type, pair)) != (int, int)
                for pair in actual)):
        raise AssertionError((fn, job, actual, expected))


def check(path):
    source = spec_from_file_location("editor_trial", path)
    trial = module_from_spec(source)
    source.loader.exec_module(trial)
    _require(type(label()) is tuple and len(label()) == 2)
    _require(all(type(s) is str and s.isascii() and len(s) <= 80 for s in label()))
    jobs = []
    for seed in (1, 2):
        pair = cases(seed)
        _require(type(pair) is dict and tuple(pair) == ("ordinary", "adverse"))
        _require(pair == cases(seed))
        _require(pair["ordinary"][1] == pair["adverse"][1])
        for job in pair.values():
            _require(type(job) is tuple and len(job[1]) == 144 and len(job[2]) == 72)
            _require(len(repr(job)) < 1 << 20)
            plan = list(job[1])
            for (i, clear), (j, event) in zip(job[2][::2], job[2][1::2]):
                _require(clear == "." and plan[j] == "." and plan[i] == event != ".")
                plan[i], plan[j] = clear, event
            jobs.append(job)
    _require(jobs[0] != jobs[2] and jobs[1] != jobs[3])
    jobs.extend(_extra())
    saved = []
    for job in jobs:
        expected = _replay(job)
        for solve in (trial.direct, trial.strong, trial.optimized, special):
            result = solve(job)
            _verify(solve.__name__, job, result, expected)
            saved.append((solve.__name__, job, result, expected))
    for record in saved:
        _verify(*record)
    print("ok", len(jobs), "plans,", sum(len(job[2]) for job in jobs), "edits per method")


if __name__ == "__main__":
    check(sys.argv[1])
