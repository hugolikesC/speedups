"""Compare four tape engines with an independent sparse interpreter."""
from dataclasses import astuple, replace
from itertools import product
from math import lcm
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from tape import build, run_many
from workloads import Workload, cases, expected

if not __debug__:
    raise SystemExit("Enable Python assertions for this test.")

LIMIT = 1 << 60
FAST = ("block", "strip", "auto")


def reference(q, summary=False):
    """Execute literal transitions on a set of occupied signed cell indices."""
    rows = q.table.split("_")
    tape = {q.offset+i for i, b in enumerate(q.bits) if b == "1"}
    low = min(0, q.offset) if q.bits else 0
    high = max(0, q.offset+len(q.bits)-1) if q.bits else 0
    state, head, ticks = q.start, 0, 0
    while ticks < q.steps and state != "Z":
        pos = 3 * (head in tape)
        digit, move, state = rows[ord(state)-ord("A")][pos:pos+3]
        (tape.add if digit == "1" else tape.discard)(head)
        head += 1 if move == "R" else -1
        low, high = min(low, head), max(high, head)
        ticks += 1
    bits = "-" if summary else "".join("01"[i in tape] for i in range(low, high+1))
    return q.name, ticks, state, head, low, high, len(tape), bits


def compare(binary, queries, targets, engine, width, output="full", **limits):
    results = run_many(binary, queries, engine=engine, width=width, output=output, **limits)
    assert len(results) == len(queries) == len(targets)
    for q, r, expected in zip(queries, results, targets):
        actual = r.name, r.steps, r.state, r.head, r.low, r.high, r.ones, r.tape
        assert actual == expected, (engine, width, q, actual, expected)
        costs = r.literal, r.cached, r.repeated, r.cycles, r.affine
        assert min(*costs, r.work, r.visits) >= 0 and sum(costs) == r.steps, (engine, q, r)
        if engine == "literal":
            assert r.literal == r.work == r.steps, r
    return results


def samples():
    yield from cases(4097)
    # All one-state tables on two initial reads, including both halting moves.
    actions = ["".join(t) for t in product("01", "LR", "AZ")]
    for i, (a, b) in enumerate(product(actions, repeat=2)):
        for bit in "01":
            yield Workload(f"one{i}_{bit}", a+b, "010"+bit+"100", -3, "A", 37)
    rng = Random(371)
    for n in (2, 3, 7, 17, 24, 25):
        labels = "ABCDEFGHIJKLMNOPQRSTUVWXY"[:n]
        for i in range(5):
            target = labels + ("Z" if i % 3 == 0 else "")
            actions = [rng.choice("01")+rng.choice("LR")+rng.choice(target) for _ in range(2*n)]
            table = "_".join(a+b for a, b in zip(actions[::2], actions[1::2]))
            seed = "".join(rng.choice("01") for _ in range(rng.randrange(1, 49)))
            yield Workload(f"mix{n}_{i}", table, seed, rng.randrange(-60, 21), labels[-1], 521)
    for i, offset in enumerate((-32, -17, -1, 0, 1, 15, 31)):
        for steps in (0, 1, 17, 65):
            yield Workload(f"seed{i}_{steps}", "1LA0RA", "001001011000", offset, "A", steps)
    for i, shift in enumerate((-1000000, 1000000)):
        yield Workload(f"empty{i}", "1LZ0RZ", "", shift, "A", LIMIT)
    yield Workload("same label", "1LA0RZ", "1", 0, "A", LIMIT)
    yield Workload("same label", "0RA1LZ", "0001", 0, "A", LIMIT)


def clocks():
    # A read-only cursor reflects at the two marked endpoints. Unfolding its
    # position gives phase (5+t) modulo 34 and determines the incoming state.
    seed = "1"+"0"*16+"1"
    for t in (0, 11, 12, 13, 28, 29, 30, 33, 34, 35, 8191):
        q = Workload(f"mirror{t}", "0RA1LB_0LB1RA", seed, -5, "A", t)
        phase = (5+t) % 34
        head = min(phase, 34-phase)-5
        state = "A" if 0 < phase <= 17 else "B"
        yield q, (q.name, t, state, head, -5, 12, 2, seed)
    # A three-phase writer repeats 110. Its final landing is always blank.
    for t in (1, 2, 3, 11, 12, 13, 24, 25, 12289):
        q = Workload(f"writer{t}", "1RB1RB_1RC1RC_0RA0RA", "", 0, "A", t)
        text = "110"*(t//3)+"11"[:t % 3]+"0"
        yield q, (q.name, t, "ABC"[t % 3], t, 0, t, t-t//3, text)
    yield from sweep_clocks()


def sweep_clocks():
    # Paint three new cells at the right end and two at the left. A complete
    # round k costs (5k+6)+(5k+8) ticks, starting with k=1 and nine ones.
    grow = "1RC1RA_1LD1LB_1RE1RE_1RA1RA_1LB1LB"
    for k in (1, 37):
        low, high = -1-2*k, 7+3*k
        turn = 5*k*k+19*k
        ones = "1"*(high-low+1)
        for dt, state, head, text in ((-1, "D", low, "0"+ones[1:]),
                                       (0, "A", low+1, ones), (1, "A", low+2, ones)):
            t = turn+dt
            q = Workload(f"paint{t}", grow, "1"*9, -1, "A", t)
            yield q, (q.name, t, state, head, low, high, text.count("1"), text)
        for j, state in enumerate("ACEB"):
            t = turn+8+5*k+j
            q = Workload(f"paint{t}", grow, "1"*9, -1, "A", t)
            head = high+1+j if j < 3 else high+2
            text = ones+"1"*j+("0" if j < 3 else "")
            yield q, (q.name, t, state, head, low, low+len(text)-1, len(ones)+j, text)

    # Remove one outer cell per pass. With m ones left, a pass takes m+2
    # ticks. Both parities terminate two ticks after the last erasure.
    shrink = "0LC1RA_0RD1LB_0RZ0LB_0LZ0RA"
    for size in (128, 129):
        for j in (size//2, size-3, size-1, size):
            t = j*(2*size+5-j)//2
            left, right = j//2, (j+1)//2
            head = size-1-right if j % 2 else left
            text = "0"*(1+left)+"1"*(size-j)+"0"*(1+right)
            q = Workload(f"trim{size}_{j}", shrink, "1"*size, 0, "A", t)
            yield q, (q.name, t, "AB"[j % 2], head, -1, size, size-j, text)
        q = replace(q, name=f"empty{size}", steps=t+17)
        yield q, (q.name, t+2, "Z", head, -1, size, 0, text)


def warm(binary, engine):
    # First enter at A, then execute Y inside the interval. Change an unused
    # action in A, then an observed one in Y (slot 48), then restore it.
    def query(name, first, last):
        rows = [first]+["0LZ1RZ"]*23+[last]
        return Workload(name, "_".join(rows), "", 0, "A", 5)
    a = query("cold", "1RY1RA", "1RY0LY")
    b = query("reused", "1RY0RZ", "1RY0LY")
    seq = [a, b]
    for key, action in (("write", "0RY"), ("move", "1LY"), ("target", "1RZ")):
        seq.extend([query(key, "1RY0RZ", action+"0LY"), replace(b, name="restored")])
    truth = [reference(q) for q in seq]
    cold = compare(binary, [b], [truth[1]], engine, 4)[0]
    hit = compare(binary, seq, truth, engine, 4)[1]
    assert hit.cached > cold.cached and hit.literal < cold.literal, (engine, cold, hit)
    return hit.cached-cold.cached


def replay_limits(binary):
    # Each isolated run starts cold. Measure its cost, replay at that exact
    # limit, then require failure one unit short. Cover both erasure parities.
    skips = {}
    for q, target in sweep_clocks():
        if q.name not in ("paint7548", "empty128", "empty129"):
            continue
        first, = compare(binary, [q], [target], "auto", 1)
        assert first.affine > 0 and first.work > 1, first
        exact, = compare(binary, [q], [target], "auto", 1, work=first.work)
        assert first == exact
        try:
            run_many(binary, [q], engine="auto", width=1, output="full", work=first.work-1)
        except RuntimeError as exc:
            assert "work limit exceeded" in str(exc), exc
            skips[q.name] = first.affine
        else:
            raise AssertionError(("missing resource cutoff", q))
    assert len(skips) == 3
    return skips


def stream_cases(width, period, large):
    for sign, d in ((1, "R"), (-1, "L")):
        if period:
            # Two marks per period. Keep a seed behind the starting head.
            states = "ABCDEFGHIJKLMNOPQRSTUVWXY"[:period]
            word, start, tail = "11"+"0"*(period-2), period//2, "1010011"
            table = "_".join(f"{bit}{d}{states[(i+1) % period]}0{d}Z"
                             for i, bit in enumerate(word))
            cycle = word[start:]+word[:start]
            stride = lcm(width, period)
        else:
            # Alternate one and three ticks per cell. A writes 1, B backs
            # up, C erases the earlier 1, D writes 1. This rewrites the
            # trailing word across odd-width boundaries and emits 01.
            back = "L" if d == "R" else "R"
            table = f"1{d}B1{d}B_0{back}C0{back}C_0{d}D0{d}D_1{d}A1{d}A"
            states, start, tail, stride = "ABCD", 0, "", 4*width
        # The first leftward exit includes the step from zero to minus one.
        lag = int(d == "L")
        edge = lag+stride*((LIMIT-lag-4)//stride if large else 4096//stride+3)
        for t in list(range(edge-1, edge+4))+([LIMIT] if large else []):
            q = Workload(f"stream{d}_{t}", table, tail, -len(tail) if d == "R" else 1,
                         states[start], t)
            if not large:
                yield q, reference(q)
            elif period:
                k, r = divmod(t, period)
                lo, hi = (-len(tail), t) if d == "R" else (-t, len(tail))
                ones = tail.count("1")+2*k+cycle[:r].count("1")
                yield q, (q.name, t, states[(start+r) % period], sign*t, lo, hi, ones, "-")
            else:
                k, r = divmod(t, 4)
                head, far = sign*(2*k+r % 2), sign*(2*k+int(r > 0))
                ones = k+int(r in (1, 2))
                yield q, (q.name, t, states[r], head, min(0, far), max(0, far), ones, "-")
        if period and not large:
            # A distant marked cell must stop the writer after the blank gap.
            q = Workload("marker"+d, table, "1", sign*edge, states[start], edge+2)
            yield q, reference(q)


def streams(binary):
    counts = [0, 0]
    for width, period in ((1, 7), (3, 5), (4, 6), (12, 8), (16, 25), (5, 0)):
        for large in (False, True):
            tests, targets = zip(*stream_cases(width, period, large))
            results = compare(binary, tests, targets, "auto", width,
                              "summary" if large else "full", work=4096 if large else 50000)
            assert all(r.repeated > 0 for r in results if r.state != "Z")
            counts[large] += len(results)
    print(f"Matched {counts[0]} periodic tapes and {counts[1]} summaries near 2^60.")


def nested(binary):
    def ternary(n):
        # Each leftward trit uses two cells, nearest bit first. The sentinel
        # sits at +1. A pass costs four ticks plus four per trailing two.
        digits, k = [], n
        while k:
            k, digit = divmod(k, 3)
            digits.append(digit)
        bits = "".join(("00", "01", "10")[d] for d in digits)[::-1]+"1"
        q = Workload(f"trits{n}", "0LB0LC_1RD0RE_0LA1LA_0RD1LA_1RD1RD",
                     "1", 1, "A", 6*n-2*sum(digits))
        return q, (q.name, q.steps, "A", 0, 1-2*len(digits), 1, bits.count("1"), bits)

    for n in range(1, 85):
        q, target = ternary(n)
        assert reference(q) == target
    counts = (3**25-1, 3**25, 3**25+1, 3**25+2*3**18+3**7+2, 3**36-1)
    tests = [ternary(n) for n in counts]
    for gap in (0, 1, 2, 9, 63, 127):
        q = next(q for q in cases(LIMIT-gap) if q.name == "binary-increment")
        tests.append((q, (q.name, *astuple(expected(q)))))
    results = compare(binary, *zip(*tests), "auto", 12, work=250000)
    assert all(r.cached > 0 for r in results)
    print(f"Matched {len(results)} complete counter tapes under a 250,000 work cap.")

    # At width six the outer window exits at +96 or -97. Warm a full
    # traversal, stop on either side of that exit, then change F on zero.
    table = "1RF1RB_1LC0RA_0RE1LD_0LC1LC_0RA1RA_1RF1RF"
    for mirror in (False, True):
        long = Workload("outer", table, "10"*8, 0, "A", 3000)
        changed = replace(long, table=table[:-6]+"0RF1RF")
        batch = [long, *(replace(long, steps=t+mirror) for t in range(2613, 2616)), changed, long]
        if mirror:
            swap = str.maketrans("LR", "RL")
            batch = [replace(q, table=q.table.translate(swap), bits=q.bits[::-1], offset=-15)
                     for q in batch]
        compare(binary, batch, [reference(q) for q in batch], "auto", 6)
    print("Matched 12 outer-window tapes across clipping, mutation and restoration.")


def rejected(binary):
    q = Workload("valid", "1RA1LA", "0", 0, "A", 5)
    edits = [dict(table=t) for t in ("1RA0RY", "0RA0RA_", "1SA1RA", "_".join(["1RA1LA"]*26))]
    edits += [dict(bits="012"), dict(offset=-1000001), dict(offset=1000001),
              dict(start="B"), dict(start="Z"), dict(steps=-1), dict(steps=LIMIT+1),
              dict(offset=True), dict(steps=3.5)]
    options = [dict(width=0), dict(width=17), dict(width=True), dict(output="invalid"),
               dict(engine="invalid"), dict(work=0), dict(work=1000000001)]
    trials = [(replace(q, **e), {}, ValueError) for e in edits]
    trials += [(q, option, ValueError) for option in options]
    trials.append((q, dict(engine="literal", work=4), RuntimeError))
    for item, kwargs, error in trials:
        try:
            run_many(binary, [item], **kwargs)
        except error:
            continue
        raise AssertionError((item, kwargs, error))
    return len(trials)


def check(binary):
    assert run_many(binary, []) == []
    inputs = list(samples())
    targets = [reference(q) for q in inputs]
    for q, target in clocks():
        assert reference(q) == target
        inputs.append(q)
        targets.append(target)
    far = [Workload(f"far{i}", "1RZ0LZ", "000", d, "A", LIMIT)
           for i, d in enumerate((-1000000, 1000000))]
    brief = [reference(q, True) for q in far]
    total = 0
    observed = set()
    for engine in ("literal", *FAST):
        widths = (12,) if engine == "literal" else (1, 2, 3, 7, 12, 16)
        for width in widths:
            results = compare(binary, inputs, targets, engine, width)
            for field in ("cached", "repeated", "cycles", "affine"):
                if any(getattr(r, field) for r in results):
                    observed.add(field)
            total += len(inputs)
        compare(binary, far, brief, engine, 12, "summary")
    reuse = {engine: warm(binary, engine) for engine in FAST}
    assert observed == {"cached", "repeated", "cycles", "affine"}
    print(f"Main matrix matched {total} full tapes and {4*len(far)} extreme-offset summaries.")
    print("Exercised nonliteral clock counters", ", ".join(sorted(observed)))
    print("Additional cached ticks after an unused transition changed", reuse)
    print("Affine ticks checked at exact work limits", replay_limits(binary))
    streams(binary)
    nested(binary)
    print(f"Rejected {rejected(binary)} invalid or over-budget calls.")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        check(build(Path(directory)))
