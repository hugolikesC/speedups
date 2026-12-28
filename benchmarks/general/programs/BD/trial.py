"""Repair additive finite-state scans after online edits of byte streams."""

from bisect import bisect_left, bisect_right
from random import Random


def label():
    return ("Count active commas in edited configuration text",
            "Audit completed kits in a packing line event log",
            "Revise charges for consecutive high meter readings",
            "Toggle quoting across a long unbroken configuration line")


def _rules(kind):
    # A row of the table maps each raw byte to (next state, contribution).
    if kind == "config":
        comma, quote, escape, newline = b',"\\\n'
        table = [[(s, 0)] * 256 for s in (0, 1, 0, 1)]
        table[0][comma] = (0, 1)
        table[0][quote], table[1][quote] = (1, 0), (0, 0)
        table[0][escape], table[1][escape] = (2, 0), (3, 0)
        for row in table:
            row[newline] = (0, 0)
    elif kind == "kits":
        standard, fragile, paper, bubble, cancel, close = b"SFPBXC"
        table = [[(s, 0)] * 256 for s in range(4)]
        for s, row in enumerate(table):
            row[standard], row[fragile] = (1, 0), (2, 0)
            row[cancel], row[close] = (0, 0), (0, int(s == 3))
        table[1][paper], table[2][bubble] = (3, 0), (3, 0)
    elif kind == "meter":
        low, medium, high = b"LMH"
        table = [[(s, 0)] * 256 for s in range(4)]
        for s, row in enumerate(table):
            row[low], row[medium] = (0, 0), (0, 2)
            row[high] = (min(s + 1, 3), (3, 4, 6, 9)[s])
    else:
        raise ValueError(kind)
    return table


def _scan(table, data, state=0):
    total = 0
    for byte in data:
        state, fee = table[state][byte]
        total += fee
    return total, state


def direct(payload):
    kind, initial, edits = payload
    table, data = _rules(kind), bytearray(initial)
    answers = [_scan(table, data)]
    for p, d, added in edits:
        data[p:p + d] = added
        answers.append(_scan(table, data))
    return tuple(answers)


def _blocks(table, data, edits):
    # Keep movable block ends. Only touched blocks lose their memo entries.
    ends = list(range(16, len(data), 16)) + [len(data)]
    runs, cache = [], []
    left = total = state = 0
    for right in ends:
        run = _scan(table, data[left:right], state)
        runs.append(run)
        cache.append({state: run})
        total += run[0]
        state, left = run[1], right
    answers = [(total, state)]
    for p, d, added in edits:
        first = bisect_right(ends, p, 0, len(ends) - 1)
        last = first if d <= 1 else bisect_left(ends, p + d, first)
        delta = len(added) - d
        if delta:
            for i in range(first, last):
                ends[i] = p + len(added)
            for i in range(last, len(ends)):
                ends[i] += delta
        data[p:p + d] = added
        left = ends[first - 1] if first else 0
        state = runs[first - 1][1] if first else 0
        for i in range(first, len(ends)):
            right = ends[i]
            memo = cache[i]
            if i <= last:
                memo.clear()
                run = None
            else:
                run = memo.get(state)
            if run is None:
                run = memo[state] = _scan(table, data[left:right], state)
            old = runs[i]
            runs[i] = run
            total += run[0] - old[0]
            state, left = run[1], right
            if i >= last and state == old[1]:
                break
        answers.append((total, runs[-1][1]))
    return answers


def strong(payload):
    kind, initial, edits = payload
    return tuple(_blocks(_rules(kind), bytearray(initial), edits))


def optimized(payload):
    kind, initial, edits = payload
    table, data = _rules(kind), bytearray(initial)
    state = total = 0
    cuts = bytearray(1)
    for byte in data:
        state, fee = table[state][byte]
        total += fee
        cuts.append(state)
    answers = [(total, state)]
    wide = 0
    stream = iter(edits)
    for p, d, added in stream:
        # cuts[i] is the incoming state at byte i, including an EOF cut.
        state = cuts[p]
        if d == len(added) == 1:
            row = table[state]
            new = added[0]
            state, fee = row[new]
            total += fee - row[data[p]][1]
            data[p] = new
            i = p + 1
        else:
            for j in range(p, p + d):
                total -= table[cuts[j]][data[j]][1]
            fresh = bytearray()
            for byte in added:
                fresh.append(state)
                state, fee = table[state][byte]
                total += fee
            data[p:p + d] = added
            cuts[p:p + d] = fresh
            i = p + len(added)

        # The old exit cut now sits at i, aligned with the unchanged suffix.
        end = len(data)
        while state != cuts[i]:
            old = cuts[i]
            cuts[i] = state
            if i == end:
                break
            byte = data[i]
            state, fee = table[state][byte]
            total += fee - table[old][byte][1]
            i += 1
        answers.append((total, cuts[-1]))

        # Two consecutive long repairs justify switching to block summaries.
        if (i - p - len(added)) * 2 > end:
            wide += 1
            if wide == 2:
                answers.extend(_blocks(table, data, stream)[1:])
                break
        else:
            wide = 0
    return tuple(answers)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def pick(options):
        return options[draw(len(options))]

    def corrections(kind, initial, alphabet):
        n = len(initial)
        edits = []
        for _ in range(98 + draw(23)):
            p = draw(n)
            op = draw(12)
            if not n:
                d, size = 0, 1
            elif op < 8:
                d, size = 1, 1
            elif op == 8:
                d, size = 0, 1
            elif op == 9:
                d, size = 1, 0
            else:
                d, size = min(n - p, 2 + draw(3)), 1 + draw(4)
            added = bytes(pick(alphabet) for _ in range(size))
            edits.append((p, d, added))
            n += size - d
        return kind, initial, tuple(edits)

    values = (b"blue", b"tiny", b'"a,b"', b"north", b"2", b"on", b"one\\,two")
    config = b"\n".join(b"item=" + b",".join(pick(values) for _ in range(4))
                        for _ in range(9 + draw(3)))
    first = corrections("config", config, b"redblue1234567,,,\\\"\n")

    batches = (b"S.P.C", b"F.BC", b"F.P.B.C", b"SPPC", b"S.X", b"FBX", b"FBC")
    kits = b"".join(pick(batches) for _ in range(56 + draw(9)))
    second = corrections("kits", kits, b"SSFFPPBB..CCCX")

    periods = (b"LMHHHL", b"LLLM", b"HHHHM", b"ML?H", b"LLMM", b"H?HHHH")
    readings = b"".join(pick(periods) for _ in range(51 + draw(8)))
    third = corrections("meter", readings, b"LLLMMMHHHH?")

    line = bytearray(pick(b"abcxyz,,,12") for _ in range(240 + draw(47)))
    original = bytes(line)
    edits = []
    for _ in range(94 + draw(19)):
        p = draw(len(line) // 6)
        line[p] = pick(b"ab,") if line[p] == 34 else 34
        edits.append((p, 1, bytes((line[p],))))
    adverse = ("config", original, tuple(edits))
    return {"first": first, "second": second, "third": third, "adverse": adverse}
