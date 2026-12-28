"""Bounded differential and guard tests for constant-action streams."""

import importlib.util
import sys
from copy import deepcopy
from itertools import permutations, product


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    """Literal ticks with list-based priority selection and explicit rounding."""
    kind, state, runs = payload
    score = 0
    events = []
    for action, count in runs:
        for _ in range(count):
            if kind == "dispatch":
                balances = [a + b for a, b in zip(state[:3], action)]
                winner = balances.index(max(balances))
                balances[winner] -= sum(action)
                if state[3] != -1 and winner != state[3]:
                    score += 1
                state = (*balances, winner)
                events.append(winner)
            elif kind == "tank":
                depth, old = state
                change = int(depth >= 20) - int(depth <= 8)
                speed = min(7, max(0, old + change))
                if speed != old:
                    events.append(speed)
                score += speed ** 2
                state = (max(0, depth + action - speed), speed)
            elif kind == "print":
                q, r = divmod(3 * state[0] + state[1], 4)
                value = action + q + int(r >= 2)
                lit = int(value > 7)
                events.append(255 * lit)
                score += lit
                state = (value - 15 * lit, state[0])
            else:
                raise ValueError(kind)
    return state, score, bytes(events)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(i, j) for i, j in zip(a, b))
    return a == b


def certified_pairs(payload):
    """Try two decisions, then solve all four integer winner inequalities."""
    _, state, runs = payload
    credit = state[:3]
    prev = state[3]
    output = bytearray()
    steps = switches = guards = 0
    for weights, left in runs:
        debit = sum(weights)
        while left:
            width = min(2, left)
            start = credit
            pattern = []
            inequalities = []
            for _ in range(width):
                deposited = [credit[i] + weights[i] for i in range(3)]
                winner = max(range(3), key=deposited.__getitem__)
                for rival in range(3):
                    if rival != winner:
                        # A lower-index rival wins an equality.
                        slack = deposited[winner] - deposited[rival] - (rival < winner)
                        inequalities.append((winner, rival, slack))
                deposited[winner] -= debit
                credit = tuple(deposited)
                pattern.append(winner)
            steps += width
            drift = tuple(b - a for a, b in zip(start, credit))
            copies = left // width
            for winner, rival, slack in inequalities:
                guards += 1
                erosion = drift[rival] - drift[winner]
                if erosion > 0:
                    copies = min(copies, 1 + slack // erosion)
            credit = tuple(x + copies * dx for x, dx in zip(start, drift))
            output.extend(bytes(pattern) * copies)
            if prev >= 0 and prev != pattern[0]:
                switches += 1
            if pattern[0] != pattern[-1]:
                switches += 2 * copies - 1
            prev = pattern[-1]
            left -= copies * width
    return ((*credit, prev), switches, bytes(output)), steps, guards


def literal_entry(payload, improved):
    """Local adapter for a tank reading below zero. Leave both modules intact."""
    kind, state, runs = payload
    for i, (flow, count) in enumerate(runs):
        if count:
            first, score, prefix = reference((kind, state, ((flow, 1),)))
            suffix = ((flow, count - 1),) + runs[i + 1:]
            final, rest, tail = improved((kind, first, suffix))
            return final, score + rest, prefix + tail
    return state, 0, b""


def cases():
    for kind, state, action in (("dispatch", (8, -3, 1, 2), (2, 1, 7)),
                                ("tank", (8, 6), 0), ("print", (7, -7), 3)):
        yield "empty", (kind, state, ())
        yield "empty", (kind, state, ((action, 0), (action, 0)))

    # Exhaust all two-credit differences in a small box with each prior ID.
    for weights in product(range(1, 4), repeat=3):
        a, b, c = weights
        for x, y, last in product(range(-2, 3), range(-2, 3), range(-1, 3)):
            yield "small priorities", ("dispatch", (x, y, 0, last),
                                       ((weights, 15), ((c, b, a), 0), ((b, c, a), 6)))

    # Choose initial credits by inverting the first deposit. Hit every pair
    # of neighbor values around both debit boundaries and the tie at zero.
    for shape in ((65, 64, 63), (62, 1, 1)):
        d = sum(shape)
        gaps = (-d - 1, -d, -d + 1, -1, 0, 1, d - 1, d, d + 1)
        for w in sorted(set(permutations(shape))):
            a, b, c = w
            for u, v in product(gaps, repeat=2):
                state = (0, a - b - u, a - c - v, 1)
                yield "guard boundaries", ("dispatch", state,
                                           ((w, 129), ((c, a, b), 4), (w, 7)))

    for a in (60, 61, 62, 3072):
        limit = 2 * ((a + 2) // 3)
        for w in sorted(set(permutations((a, a, 1)))):
            for length in (limit - 1, limit, limit + 1, limit + 2):
                yield "pair boundary", ("dispatch", (0, 0, 0, -1), ((w, length),))

    for a in (6144, 1 << 2048):
        yield "long alternating", ("dispatch", (0, 0, 0, -1), (((a, a, 1), 4096),))
    yield "no pair reuse", ("dispatch", (0, 0, 0, -1), (((1, 1, 1), 300),))
    # After 32767 pairs the credits vanish. The next exact cycle straddles
    # the boundary between packed tally blocks, followed by a partial lap.
    yield "packed boundary", ("dispatch", (32767, 32767, -65534, -1),
                              (((200000, 200000, 1), 65534),
                               ((1, 1, 1), 9), ((3, 1, 2), 13)))

    for depth, speed, flow in product(range(24), range(8), range(8)):
        runs = ((flow, 55), (1, 0), (7 - flow, 10), (flow, 27))
        yield "tank thresholds", ("tank", (depth, speed), runs)
    for d in (24, 10**60):
        yield "tank saturated", ("tank", (d, 7), ((7, 100), (0, 90), (3, 1)))
    for gray in range(16):
        for pair in product((-7, -1, 0, 1, 7), repeat=2):
            runs = ((gray, 31), (gray, 1), (15 - gray, 0), (15 - gray, 83), (gray, 17))
            yield "print resets", ("print", pair, runs)
    for pair in ((-900, 1200), (8, 7), (7, -8), (10**20, 20)):
        yield "print transient", ("print", pair, ((0, 110), (15, 12), (4, 30)))


def signed_entries():
    # No bound on the initial reading is written in the integer-state API.
    # Separate these cases so a physically nonnegative domain can be assessed.
    for depth, flow, length in product((-1, -2, -3, -4), range(4), range(4)):
        yield "signed entry", ("tank", (depth, 0), ((flow, length),))
    yield "split entry", ("tank", (-2, 0), ((1, 1), (1, 1)))
    yield "delayed event", ("tank", (-2, 0), ((1, 22),))
    yield "split event", ("tank", (-2, 0), ((1, 1), (1, 21)))
    yield "leading zero", ("tank", (-2, 0), ((5, 0), (1, 22), (2, 3)))


def main(original_path, improved_path):
    direct = load("original", original_path).direct
    improved = load("candidate", improved_path).improved
    failures = {}
    counts = {}
    prior = []

    def check(tag, payload, actual, expected):
        counts[tag] = counts.get(tag, 0) + 1
        if not same(actual, expected):
            failures[tag] = failures.get(tag, 0) + 1
            if failures[tag] == 1:
                print("FAIL", tag, repr(payload)[:280])
                print("expected", repr(expected)[:240], "received", repr(actual)[:240])

    for signed, stream in ((False, cases()), (True, signed_entries())):
        for label, payload in stream:
            want = reference(payload)
            results = []
            for name, method in (("direct", direct), ("improved", improved)):
                tag = name + (" signed" if signed else " ordinary")
                try:
                    answer = method(payload)
                except Exception as exc:
                    answer = (type(exc).__name__, str(exc))
                check(tag, payload, answer, want)
                results.append((name, payload, answer, deepcopy(answer)))
            for name, saved_payload, saved, expected in prior:
                check(name + " retained", saved_payload, saved, expected)
            # Lifetime is independent of whether the original result was right.
            prior = results
            if payload[0] == "dispatch":
                other, literal, guards = certified_pairs(payload)
                check("pair certificate", payload, other, want)
                if label in ("long alternating", "no pair reuse"):
                    print(label, "weight bits", payload[2][0][0][0].bit_length(),
                          "jobs", len(want[2]), "probe steps", literal, "guards", guards)
            if signed:
                check("entry adapter", payload, literal_entry(payload, improved), want)
            if label in ("split entry", "delayed event", "split event"):
                print(label, "expected", want, "received", results[1][2])

    for name, saved_payload, saved, expected in prior:
        check(name + " retained", saved_payload, saved, expected)
    for name, count in counts.items():
        print(name, count, "checks", failures.get(name, 0), "failures")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply trial.py followed by improved.py")
    main(*sys.argv[1:])
