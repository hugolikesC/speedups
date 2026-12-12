"""Independent output, read-set and stream checks. Only direct runs are timed."""

import argparse
import re
import sys
from statistics import median
from time import perf_counter_ns

from cases import cases


def _guide_reference(page, state):
    key = "body/" + page
    needed = {key}
    if key not in state:
        return None, needed
    needed.add("title/" + page)
    fields = [state.get("title/" + page, "")]
    for line in state[key].split("\n"):
        if line[:1] == "@":
            notice = "notice/" + line[1:]
            needed.add(notice)
            fields.append(state.get(notice, ""))
        else:
            fields.append(line)
    # Build each posting by searching the whole normalized token sequence.
    tokens = []
    for field in fields:
        for raw in re.findall(r"\S+", field):
            word = re.sub(r'^[.,!?"()]+|[.,!?"()]+$', "", raw).casefold()
            if word:
                tokens.append(word)
    lines = []
    for term in sorted(set(tokens)):
        positions = [str(i) for i, word in enumerate(tokens) if word == term]
        lines.append(" ".join([term] + positions))
    return "\n".join(lines), needed


def _board_reference(trip, state):
    line = state["line/" + trip]
    code = state["stop/" + trip]
    name = state["name/" + code]
    eta = state.get("eta/" + trip)
    needed = {"line/" + trip, "stop/" + trip, "name/" + code, "eta/" + trip, "columns"}
    if eta is None:
        status = "--"
    elif eta == "cancelled":
        status = "cancel"
    else:
        needed.add("minute")
        remaining = max(eta - state["minute"], 0)
        status = str(remaining) + " min" if remaining else "due"
    prefix = line.ljust(4) + " "
    suffix = " " + status.rjust(7)
    cells = state["columns"] - len(prefix + suffix)
    if len(name) > cells:
        needed.add("short/" + code)
        name = state.get("short/" + code, name)
    if len(name) > cells:
        name = name[:cells - 1] + "~"
    return prefix + name.ljust(cells) + suffix, needed


def _apply(state, delta):
    for k, v in delta.items():
        if v is None:
            state.pop(k, None)
        else:
            state[k] = v


def _direct(evaluate, initial, frames):
    state = initial.copy()
    read = state.get
    outputs = []
    for delta, requests in frames:
        _apply(state, delta)
        outputs.append([evaluate(request, read) for request in requests])
    return outputs


def _validate(case, reference):
    name, evaluate, initial, frames = case
    assert type(initial) is dict and type(frames) is list
    assert all(type(k) is str and type(v) in (str, bytes, int) for k, v in initial.items())
    history, state = {}, initial.copy()
    changes = missing = deletions = calls = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        delta, requests = frame
        assert type(delta) is dict and type(requests) is list
        assert all(type(k) is str and (v is None or type(v) in (str, bytes, int))
                   for k, v in delta.items())
        assert all(type(r) is str for r in requests)
        deletions += sum(v is None and k in state for k, v in delta.items())
        _apply(state, delta)
        for request in requests:
            seen = set()

            def read(k):
                assert type(k) is str
                seen.add(k)
                return state.get(k)

            actual = evaluate(request, read)
            expected, required = reference(request, state)
            assert type(actual) is type(expected) and actual == expected, (name, request)
            assert seen == required, (name, request, seen ^ required)
            if request in history and history[request] != seen:
                changes += 1
            history[request] = seen
            missing += bool(seen - state.keys())
            calls += 1
    assert changes and deletions and missing
    return f"{len(frames)} frames, {calls} requests, {changes} read-set changes"


def _examples(index, render):
    source = {"title/x": "CAFÉ", "body/x": "Park, café!\n@hill\n@missing\n@hill",
              "notice/hill": "Hill."}
    trace = []

    def read(key):
        trace.append(key)
        return source.get(key)

    assert index("x", read) == "café 0 2\nhill 3 4\npark 1"
    assert trace.count("notice/hill") == 2
    source["notice/missing"] = "Park"
    assert index("x", source.get) == "café 0 2\nhill 3 5\npark 1 4"
    assert index("x", {"body/x": ""}.get) == ""
    assert index("x", {}.get) is None

    board = {"line/x": "A49", "stop/x": "b", "name/b": "Longwater Terminal",
             "eta/x": 345, "minute": 340, "columns": 20}
    assert render("x", board.get) == "A49  Longwa~   5 min"
    board["short/b"] = "Pier"
    assert render("x", board.get) == "A49  Pier      5 min"
    board["eta/x"] = "cancelled"
    del board["minute"]
    assert render("x", board.get) == "A49  Pier     cancel"
    assert render("x", {}.get) is None


def main():
    if not __debug__:
        raise RuntimeError("checks require assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time", action="store_true", help="time direct evaluation only")
    args = parser.parse_args()
    print("Python", sys.version.split()[0])
    previous = None
    for seed in (17, 88031, -29):
        batch = list(cases(seed))
        assert [c[0] for c in batch] == ["m-guide-index", "m-departure-display"]
        _examples(batch[0][1], batch[1][1])
        for case, oracle in zip(batch, (_guide_reference, _board_reference)):
            name, evaluate, initial, frames = case
            summary = _validate(case, oracle)
            if args.time:
                times = []
                for _ in range(7):
                    start = perf_counter_ns()
                    results = _direct(evaluate, initial, iter(frames))
                    times.append(perf_counter_ns() - start)
                    assert len(results) == len(frames)
                    del results
                summary += f", direct median {median(times[2:]) / 1e6:.3f} ms"
            print(seed, name, summary)
        again = list(cases(seed))
        for i, case in enumerate(batch):
            assert type(case) is tuple and len(case) == 4
            assert case == again[i] and case[2] is not again[i][2] and case[3] is not again[i][3]
            if previous is not None:
                assert case[2:] != previous[i][2:]
        previous = batch


if __name__ == "__main__":
    main()
