"""Compare nested query answers to two flat, whole-dashboard calculations."""
from hashlib import sha256
import json
import re

from workload import cases


def _tickets(inputs):
    team, view, cutoff, style = inputs[:4]
    limits = [v if v is not None else base
              for base, v in zip(inputs[4:10], inputs[10:16])]
    margins, priorities, shown, cards = [], [], [], []
    for number in range(80):
        base = 16 + 6 * number
        owner, tier, forecast, severity, manual, state = inputs[base:base + 6]
        budget = limits[owner] // (2 if tier == "plus" else 1)
        margins.append(budget - forecast)
        automatic = min(3, severity + (forecast > budget) + (forecast >= budget - 15))
        priority = automatic if manual is None else manual
        priorities.append(priority)
        include = (team in (None, owner) and priority >= cutoff and
                   (state == "open" or (state == "held" and view == "backlog")))
        shown.append(priority if include else None)
        level = ("routine", "watch", "urgent", "critical")[priority]
        title = "T%03d · %s" % (number + 1, level)
        if style == "detail":
            title += " · %+d min" % margins[-1]
        cards.append(title if include else None)
    badges = [sum(v is not None and v >= 2 for v in shown[j:j + 10])
              for j in range(0, 80, 10)]
    return (*limits, *margins, *priorities, *shown, *cards, *badges, sum(badges))


def _report(inputs):
    week, device, metric, minimum, view, style = inputs[:6]
    rows, scores, tiles = [], [], []
    for item in range(36):
        counts, values = [], []
        for w in (week, week - 1):
            start = 6 + 144 * w + item * 4
            a, b, c, d = inputs[start:start + 4]
            visits, orders = ((a, b), (c, d), (a + c, b + d))[device]
            counts.extend((visits, orders))
            rate = None
            if visits:
                whole, rem = divmod(orders * 10000, visits)
                rate = whole + (2 * rem >= visits)
            values.append({"orders": orders, "visits": visits, "rate": rate}[metric])

        value, old = values
        delta = None if None in values else value - old
        rows.append((*counts, value, old, delta))
        score = None
        if counts[0] >= minimum:
            if view == "level":
                score = value
            elif delta is not None and ((view == "gains" and delta > 0)
                                         or (view == "losses" and delta < 0)):
                score = abs(delta)
        scores.append(score)
        text = None
        if score is not None:
            label = ("%d.%02d%%" % divmod(value, 100) if metric == "rate"
                     else format(value, ",d"))
            text = "C%02d · %s" % (item + 1, label)
            if style == "compare":
                diff = "n/a"
                if delta is not None:
                    diff = ("-" if delta < 0 else "+") + format(abs(delta), ",d")
                    if metric == "rate":
                        diff += " bp"
                text += " (%s)" % diff
        tiles.append(text)
    leaders = [max((j for j in range(i, i + 6) if scores[j] is not None),
                   key=scores.__getitem__, default=None) for i in range(0, 36, 6)]
    columns = [v for column in zip(*rows) for v in column]
    features = [tiles[j] if j is not None else None for j in leaders]
    return (*columns, *scores, *tiles, *leaders, *features)


def _valid(v):
    return (v is None or (type(v) is int and abs(v) <= 10**18)
            or (type(v) in (str, bytes) and len(v) <= 2048))


def _frame(compute, data, requests, expected):
    cache, paths, heights = {}, {}, {}

    def ask(q):
        assert type(q) is int and 0 <= q < len(expected)
        if q in cache:
            return cache[q]
        reads, children = set(), set()

        def read(i):
            assert type(i) is int and 0 <= i < len(data)
            reads.add(i)
            return data[i]

        def child(p):
            assert type(p) is int and 0 <= p < q
            children.add(p)
            return ask(p)

        answer = compute(q, read, child)
        assert _valid(answer) and type(answer) is type(expected[q])
        assert answer == expected[q], (q, answer, expected[q])
        paths[q] = (reads, children)
        heights[q] = 1 + max((heights[p] for p in children), default=0)
        assert heights[q] <= 24
        cache[q] = answer
        return answer

    ordered = tuple(map(ask, requests))
    assert ordered == tuple(expected[p] for p in requests)
    active = paths.copy()  # count only paths used by real dashboard requests
    for q in range(len(expected)):
        ask(q)  # also check each dormant question
    del ask
    return ordered, active, max(heights.values())


def _line(value):
    text = json.dumps(value, ensure_ascii=True, separators=(",", ":"))
    return (text + "\n").encode("ascii")


def _stream(seed, name, sample, reference):
    assert type(sample) is tuple and len(sample) == 4
    initial, count, compute, frames = sample
    assert type(initial) is tuple and 60 <= len(initial) <= 800 and all(map(_valid, initial))
    assert type(count) is int and 150 <= count <= 2000 and callable(compute)
    assert type(frames) is list and 60 <= len(frames) <= 160
    data = list(initial)
    previous, prior = {}, ()
    total = reached = shared = changed = rerouted = equal = depth = 0
    digest = sha256(_line(initial))
    for frame in frames:
        assert type(frame) is tuple
        edits, requests = frame
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 200
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(data) and _valid(v)
            data[i] = v
        expected = reference(data)
        assert len(expected) == count
        ordered, active, levels = _frame(compute, data, requests, expected)
        digest.update(_line((edits, requests, ordered)))
        total += len(requests)
        reached += len(active)
        depth = max(depth, levels)
        for q in previous.keys() & active.keys():
            shared += 1
            changed += expected[q] != prior[q]
            if active[q] != previous[q]:
                rerouted += 1
                equal += expected[q] == prior[q]
        previous, prior = active, expected
    assert 2000 <= total <= 20000
    assert changed and equal
    print(f"{name} seed {seed} | {total} requests | {reached} reached | depth {depth}")
    print(f"  {changed}/{shared} shared answers changed | {rerouted} dependency changes"
          f" | {equal} with equal answer")
    print(f"  SHA256 {digest.hexdigest()}")


def main():
    references = {"ticket-triage": _tickets, "campaign-spotlight": _report}
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and samples.keys() == references.keys()
        for name, sample in samples.items():
            assert type(name) is str and re.fullmatch("[a-z]+(-[a-z]+)+", name)
            _stream(seed, name, sample, references[name])
        assert samples == cases(seed)
    print("OK")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
