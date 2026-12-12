"""Independent checks for synthetic transit edits and direct replay times."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from statistics import median
from time import perf_counter_ns

from cases import cases


def routes(state, requests):
    # Build the active graph from edge records, then work backwards from port.
    incoming = defaultdict(list)
    for key, minutes in state.items():
        if key.startswith("time/"):
            _, src, dst = key.split("/")
            posted = state.get("via/" + src, state.get("next/" + src))
            if posted == dst:
                zone = state["zone/" + src]
                incoming[dst].append((src, minutes + state.get("delay/" + zone, 0)))
    distances = {"port": 0}
    frontier = ["port"]
    for _ in range(4):
        layer = []
        for dst in frontier:
            for src, duration in incoming[dst]:
                distances[src] = distances[dst] + duration
                layer.append(src)
        frontier = layer
    return [distances.get(q) for q in requests]


def transfers(state, requests):
    # Scan published departures without computing a slot index.
    trips = defaultdict(list)
    for key, seats in state.items():
        if key.startswith("seats/") and type(seats) is int:
            _, line, when = key.split("/")
            trips[line].append((int(when), seats))
    out = []
    for q in requests:
        ready = state.get("ready/" + q)
        if ready is None:
            out.append(None)
            continue
        options = trips[state["line/" + q]]
        size = state["size/" + q]
        waits = (t - ready for t, seats in options if 0 <= t - ready < 30 and seats >= size)
        out.append(min(waits, default=False))
    return out


def direct(evaluate, initial, frames):
    state = initial.copy()
    read = state.get
    for delta, requests in frames:
        for k, value in delta.items():
            if value is None:
                state.pop(k, None)
            else:
                state[k] = value
        yield [evaluate(q, read) for q in requests]


def same(a, b):
    return type(a) is type(b) and a == b


def check_data(data, allowed):
    assert type(data) is dict
    assert all(type(k) is str and type(v) in allowed for k, v in data.items())


def verify(batch, reference):
    name, evaluate, initial, frames = batch
    check_data(initial, (int, str, bytes))
    assert type(frames) is list
    state, history, traces = initial, [], {}
    shared = changed = repeated = missing = 0
    for frame in frames:
        assert type(frame) is tuple
        delta, requests = frame
        check_data(delta, (int, str, bytes, type(None)))
        assert type(requests) is list and all(type(q) is str for q in requests)
        state = {k: v for k, v in (state | delta).items() if v is not None}
        expected = reference(state, requests)
        assert len(expected) == len(requests)
        board = {}
        fanout = Counter()
        for q, answer in zip(requests, expected):
            keys = []

            def read(k):
                assert type(k) is str
                keys.append(k)
                return state.get(k)

            value = evaluate(q, read)
            assert type(value) in (int, bool, type(None))
            assert same(value, answer)
            deps = frozenset(keys)
            if q not in board:
                fanout.update(deps)
            repeated += len(keys) - len(deps)
            missing += sum(k not in state for k in deps)
            changed += q in traces and deps != traces[q]
            traces[q] = deps
            board[q] = value
        shared = max(shared, max(fanout.values(), default=0))
        history.append(board)

    outputs = list(direct(evaluate, initial, iter(frames)))
    assert len(set(map(id, outputs))) == len(outputs) == len(history)
    for (_, requests), out, board in zip(frames, outputs, history):
        assert type(out) is list and len(out) == len(requests)
        assert all(same(v, board[q]) for q, v in zip(requests, out))
    assert changed and missing
    if name == "h-diversions":
        assert shared == 49 and repeated and not traces["port"]
        assert len(set(frames[0][1])) < len(frames[0][1])
        assert history[0] == history[1] and history[1]["annex"] is None
        assert outputs[2] == [] and type(history[3]["annex"]) is int
        for i in range(4, len(history), 6):
            assert history[i + 1] == history[i + 2]  # The ordinary link is masked.
            closed = [q for q, v in history[i + 3].items() if v is None]
            assert len(closed) in (6, 7)
            assert all(history[i + 4][q] > history[i][q] for q in closed)
        cycle = {"next/x": "x", "time/x/x": 1, "zone/x": "z"}
        assert evaluate("x", cycle.get) is None
    else:
        assert 1 <= shared <= 8
        assert any(all(same(board[q], v) for board, v in zip(history, (0, False, None, 0)))
                   for q in history[0])
        # Every ready minute against one available departure, including cutoffs.
        for departure in range(0, 180, 10):
            data = {"line/g": "r", "size/g": 1, f"seats/r/{departure}": 1}
            for minute in range(-2, 183):
                data["ready/g"] = minute
                wait = departure - minute
                answer = wait if 0 <= wait < 30 else False
                if not 0 <= minute < 180:
                    answer = None
                assert same(evaluate("g", data.get), answer)
    print(f"{name} passed, {len(frames)} frames, {sum(map(len, outputs))} positions,"
          f" peak shared key {shared} IDs, {changed} read-set changes")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=430)
    parser.add_argument("--timings", action="store_true")
    args = parser.parse_args()
    data = list(cases(args.seed))
    snapshot = list(cases(args.seed))
    assert [b[0] for b in data] == ["h-diversions", "h-connections"]
    for batch, ref in zip(data, (routes, transfers)):
        assert type(batch) is tuple
        verify(batch, ref)
        if args.timings:
            _, evaluate, initial, frames = batch
            times = []
            for _ in range(9):
                start = perf_counter_ns()
                result = list(direct(evaluate, initial, iter(frames)))
                times.append(perf_counter_ns() - start)
                del result
            print(f"  Direct replay median {median(times) / 1e6:.3f} ms")
    assert [b[2:] for b in data] == [b[2:] for b in snapshot]


if __name__ == "__main__":
    main()
