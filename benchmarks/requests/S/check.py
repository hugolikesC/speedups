"""Independent scheduling oracles and checked, demand-driven full replay."""
import random
from itertools import product

from workload import cases


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def scalar(x):
    return (x is None or (type(x) is int and abs(x) <= 10**18)
            or (type(x) in (str, bytes) and len(x) <= 2048))


def earliest(times):
    return min((t for t in times if t is not None), default=None)


def finish(inputs, duration):
    return None if None in inputs else max(inputs) + duration


def desks(slots):
    # Compute all catalog alternatives, including inactive routes.
    blanks, parts, cores, routes, quotes = [], [], [], [], []
    for i in range(23):
        stock, eta1, eta2, prep = slots[4 * i:4 * i + 4]
        arrivals = [t + d for t, d in zip((eta1, eta2), slots[92:94]) if d is not None]
        blanks.append(min(arrivals, default=None))
        release = slots[94 + (i >= 12) + (i >= 20)]
        parts.append(0 if stock else finish((release, blanks[-1]), prep))
    for top in parts[:12]:
        for j, frame in enumerate(parts[12:20]):
            core = finish((top, frame, slots[97 + j]), 16)
            cores.append(core)
            for k, unit in enumerate(parts[20:]):
                local, partner = slots[105 + 2 * k:107 + 2 * k]
                first = finish((core, unit, local), (20, 24, 28)[k])
                delivered = finish((top, frame, unit), slots[119])
                second = finish((delivered, partner), (12, 18, 24)[k])
                routes.extend((first, second))
                quotes.append(earliest((first, second)) if slots[111 + j] else first)
    return blanks + parts + cores + routes + quotes


def garments(slots):
    # Retain every attainable finish time, including slower alternatives.
    kits, releases, ends, slack = [], [], [], []
    for i, approval in enumerate(slots[12:28]):
        screen, transfer = slots[28 + 2 * (i % 4):30 + 2 * (i % 4)]
        kits.append(max(approval, screen, slots[36]) + 15)
        kits.append(max(approval, transfer, slots[37]) + 6)
    cursors = [{t} for t in slots[38:46]]
    for job in range(80):
        pos = 62 + 5 * job
        blank, design, lots, mode, due = slots[pos:pos + 5]
        line = job // 10
        starts = cursors[line]
        a, b = slots[46 + line * 2:48 + line * 2]
        x, y = kits[2 * design:2 * design + 2]
        screen, transfer = max(slots[blank], x), max(slots[blank], y)
        releases.extend((screen, transfer))
        alternatives = set()
        if mode in (None, 0) and a is not None:
            alternatives.update(max(screen, t) + 18 + a * lots for t in starts)
        if mode in (None, 1) and b is not None:
            alternatives.update(max(transfer, t) + 3 + b * lots for t in starts)
        cursors[line] = alternatives
        end = min(alternatives, default=None)
        ends.append(end)
        slack.append(None if end is None else due - end)
    return kits + releases + ends + slack


def visit(q, compute, read, memo):
    if q not in memo:
        depth = 1

        def child(p):
            nonlocal depth
            require(type(p) is int and 0 <= p < q, "child ID")
            value, height = visit(p, compute, read, memo)
            depth = max(depth, 1 + height)  # Includes cached child paths.
            return value

        answer = compute(q, read, child)
        require(scalar(answer) and depth <= 24, "answer type or depth")
        memo[q] = answer, depth
    return memo[q]


def replay(sample, oracle):
    require(type(sample) is tuple and len(sample) == 4, "sample")
    initial, count, compute, frames = sample
    require(type(initial) is tuple and 60 <= len(initial) <= 800 and all(map(scalar, initial)),
            "initial values")
    require(type(count) is int and 150 <= count <= 2000 and callable(compute), "questions")
    require(type(frames) is list and 60 <= len(frames) <= 160, "frames")
    slots = list(initial)

    def read(i):
        require(type(i) is int and 0 <= i < len(slots), "input ID")
        return slots[i]

    total = reached = changed = blocked = height = 0
    for step, frame in enumerate(frames):
        require(type(frame) is tuple and len(frame) == 2, "frame")
        edits, requests = frame
        require(type(edits) is dict and type(requests) is tuple and len(requests) <= 200,
                "frame containers")
        for k, v in edits.items():
            require(type(k) is int and 0 <= k < len(slots) and scalar(v), "replacement")
            changed += slots[k] != v
            slots[k] = v
        require(all(type(q) is int and 0 <= q < count for q in requests), "request")
        memo = {}
        actual = tuple(visit(q, compute, read, memo)[0] for q in requests)
        total += len(actual)
        reached += len(memo)
        blocked += actual.count(None)
        height = max(height, max((d for _, d in memo.values()), default=0))

        # Only the requested traversal contributes to the figures above.
        expected = oracle(slots)
        require(len(expected) == count, "reference size")
        require(actual == tuple(expected[q] for q in requests), f"requested output {step}")
        for q, want in enumerate(expected):
            got = visit(q, compute, read, memo)[0]
            if type(got) is not type(want) or got != want:
                raise AssertionError(f"step {step}, question {q}, got {got!r}, want {want!r}")

    require(2000 <= total <= 20000 and 12000 <= reached <= 120000, "request volume")
    return len(initial), count, len(frames), total, reached, height, changed, blocked


def route_grid(desk):
    # Only worktop stock varies. Travel of 24 minutes makes both routes tie.
    for stocked, first, second, jig, local, partner, approved in product((0, 1), repeat=7):
        slots = [1, 30, 100, 10] * 23 + [0] * 19 + [1] * 8 + [30]
        slots[0], slots[111] = stocked, approved
        for index, enabled in zip((92, 93, 97, 105, 106), (first, second, jig, local, partner)):
            slots[index] = 0 if enabled else None
        sources = zip((0, 40, 110), (stocked, first, second))
        ready = min((t for t, enabled in sources if enabled), default=None)
        for travel in (10, 24, 40):
            slots[119] = travel
            times = []
            if ready is not None:
                if jig and local:
                    times.append(ready + 36)
                if approved and partner:
                    times.append(ready + travel + 12)
            got = visit(718, desk, slots.__getitem__, {})[0]
            require(got == min(times, default=None), "desk route grid")


def examples(samples):
    desk = samples["desk-assembly-quotes"][2]
    route_grid(desk)
    state = [1, 30, 100, 10] * 23 + [0] * 19 + [1] * 8 + [30]
    # A blank ETA is hidden by finished stock, then feeds both production routes.
    for edits, expected in (({}, 36), ({1: 55}, 36), ({0: 0}, 101), ({97: None}, 107),
                            ({111: 0}, None), ({119: 10}, None), ({111: 1}, 87)):
        for k, v in edits.items():
            state[k] = v
        memo = {}
        require(visit(718, desk, state.__getitem__, memo)[0] == expected, "desk routes")
        require((0 in memo) == (not state[0] and (state[97] is not None or bool(state[111]))),
                "inactive material")

    plan = samples["garment-shift-plans"][2]
    state = [0] * 46 + [2, 5] * 8 + [0, 0, 5, None, 120] * 80
    # Once the first order ends, the prepared kit is ready. Nine more take 28 each.
    for edits, expected in (({}, (34, 86, 286, 34)), ({115: 0}, (43, 77, 295, 34)),
                            ({48: None}, (None, None, None, 34)), ({115: 1}, (34, 86, 286, 34))):
        for k, v in edits.items():
            state[k] = v
        memo = {}
        values = tuple(visit(q, plan, state.__getitem__, memo)[0] for q in (202, 282, 211, 212))
        require(values == expected, "equipment failure or line isolation")


def main():
    before = random.getstate()
    models = {"desk-assembly-quotes": desks, "garment-shift-plans": garments}
    print("seed case inputs questions frames requests reached depth changes unavailable")
    for seed in (1, 2):
        samples = cases(seed)
        require(type(samples) is dict and samples.keys() == models.keys(), "case names")
        repeat = cases(seed)
        for name, model in models.items():
            original, again = samples[name], repeat[name]
            result = replay(original, model)
            require(original[:2] == again[:2] and original[3] == again[3], "determinism")
            print(seed, name, *result)
        examples(samples)
    require(before == random.getstate(), "global random state")


if __name__ == "__main__":
    main()
