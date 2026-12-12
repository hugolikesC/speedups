"""Bounded tape summaries and one-way transforms. Run python3 -B challenge.py."""
import argparse
from dataclasses import replace
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from tape import Query, _request, build, run_many


def rules(table):
    _request(Query("", table))
    rows = table.split("_")
    if "Z" in table or len({r[i] for r in rows for i in (1, 4)}) != 1:
        raise ValueError("requires a single direction and no halt")
    return [[(ord(r[i+2])-65, int(r[i])) for i in (0, 3)] for r in rows]


def walk(rows, q, x, n):
    y = 0
    for j in reversed(range(n)):
        q, bit = rows[q][(x >> j) & 1]
        y = (y << 1) | bit
    return q, y


def compile_window(table):
    """Find k <= 3 such that every k-bit word fixes the resulting state."""
    rows = rules(table)
    for k in range(4):
        ends = []
        for word in range(1 << k):
            states = {walk(rows, q, word, k)[0] for q in range(len(rows))}
            if len(states) != 1:
                break
            ends.append(states.pop())
        else:
            # Transform the Boolean truth table to XORs of products.
            f = [bit for q in ends for _, bit in rows[q]]
            for j in range(k+1):
                for i in range(len(f)):
                    if i & (1 << j):
                        f[i] ^= f[i ^ (1 << j)]
            terms = [tuple(j for j in range(k+1) if i >> j & 1)
                     for i, c in enumerate(f) if c]
            return rows, k, ends, terms
    raise ValueError("more than three bits of history required")


def transform(plan, x, n, start=0):
    """Scan n input bits, first cell most significant, returning state and writes."""
    rows, k, ends, terms = plan
    if x < 0 or x.bit_length() > n or not 0 <= start < len(rows):
        raise ValueError("invalid packed frame")
    if n <= k:
        return walk(rows, start, x, n)
    _, first = walk(rows, start, x >> (n-k), k)
    mask = (1 << (n-k))-1
    y = first << (n-k)
    shifted = [x >> j for j in range(k+1)]
    for term in terms:
        product = mask
        for j in term:
            product &= shifted[j]
        y ^= product
    return ends[x & ((1 << k)-1)], y


def prepare(kind, table, frames):
    """Prevalidated strings in read order, each paired with a start state."""
    frames = tuple(frames)
    if kind == "window":
        plan = compile_window(table)
        data = [(int(s or "0", 2), len(s), q) for s, q in frames]

        def run():
            return [(q, y.bit_count()) for q, y in (transform(plan, *f) for f in data)]
    elif kind == "byte":
        rows = rules(table)
        levels = [[[(q, 0)] for q in range(len(rows))]]
        for _ in range(8):
            levels.append([[(t, w+v) for r, w in row for t, v in levels[-1][r]]
                           for row in rows])
        lut = levels[8]
        data = []
        for s, q in frames:
            k = len(s) % 8
            data.append((q, k, int(s[:k] or "0", 2),
                         int(s[k:] or "0", 2).to_bytes(len(s)//8, "big")))

        def run():
            result = []
            for q, k, prefix, payload in data:
                q, ones = levels[k][q][prefix]
                for byte in payload:
                    q, inc = lut[q][byte]
                    ones += inc
                result.append((q, ones))
            return result
    elif kind == "formula" and table == FILTER:
        # Optimized competitor specialized to this one Boolean function.
        data = [((q << len(s)) | int(s or "0", 2), (1 << len(s))-1) for s,q in frames]

        def run():
            return [(x & 3, (((x & (x >> 1)) | ((x ^ (x >> 1)) & (x >> 2))) & mask).bit_count())
                    for x, mask in data]
    elif kind == "scalar":
        rows = rules(table)

        def run():
            result = []
            for s, q in frames:
                ones = 0
                for b in s:
                    q, inc = rows[q][b == "1"]
                    ones += inc
                result.append((q, ones))
            return result
    else:
        raise ValueError("unknown method or inapplicable formula")
    return run


def query(table, s, q):
    left = table[1] == "L"
    return Query("stream", table, s[::-1] if left else s, 1-len(s) if left else 0,
                 chr(65+q), len(s))


def check(binary):
    rng = Random(473)
    jobs, expected = [], []
    for k in range(4):
        for direction in "LR":
            for _ in range(3):
                # Relabel the states so their numbers do not encode the history.
                labels = list(range(1 << k))
                rng.shuffle(labels)
                rows = [""] * len(labels)
                for i, q in enumerate(labels):
                    for b in (0, 1):
                        target = labels[(2*i+b) % len(labels)]
                        rows[q] += str(rng.randrange(2)) + direction + chr(65+target)
                table = "_".join(rows)
                plan = compile_window(table)
                for n in (0, 1, 2, 3, 4, 7, 8, 9, 31, 64, 129, 1027):
                    q = rng.randrange(len(labels))
                    s = format(rng.getrandbits(n), f"0{n}b") if n else ""
                    jobs.append(query(table, s, q))
                    end, y = transform(plan, int(s or "0", 2), n, q)
                    writes = format(y, f"0{n}b") if n else ""
                    final = "0"+writes[::-1] if direction == "L" else writes+"0"
                    head = n if direction == "R" else -n
                    expected.append((n, chr(65+end), head, min(0, head), max(0, head),
                                     y.bit_count(), final))
                    for method in ("byte", "scalar"):
                        if prepare(method, table, [(s, q)])() != [(end, y.bit_count())]:
                            raise AssertionError((method, table, n))
    for engine, width in (("literal", 12), ("auto", 1), ("auto", 13)):
        results = run_many(binary, jobs, engine=engine, width=width, output="full")
        for job, r, ref in zip(jobs, results, expected):
            if (r.steps, r.state, r.head, r.low, r.high, r.ones, r.tape) != ref:
                raise AssertionError((engine, job))
    for table in ("0RA1RB_1RB0RA", "0LA1RA", "0RZ1RA"):
        try:
            compile_window(table)
        except ValueError:
            continue
        raise AssertionError("ineligible program accepted")
    print(f"{len(jobs)} full endpoints, three native comparisons each, three refusals passed")


FILTER = "0RA0RB_0RC1RD_0RA1RB_1RC1RD"  # Causal majority of three samples.


def measure(binary, frames):
    # Independent majority formula, including the two initial samples.
    answers = []
    for s, q in frames:
        x = f"{q:02b}"+s
        ones = sum(a+b+c >= 2 for a,b,c in zip(map(int, x), map(int, x[1:]), map(int, x[2:])))
        answers.append((int(x[-2:], 2), ones))
    jobs = [query(FILTER, s, q) for s, q in frames]

    def native(engine):
        rows = run_many(binary, jobs, engine=engine, width=8)
        return [(ord(r.state)-65, r.ones) for r in rows]

    tasks = {}
    for method in ("scalar", "byte", "window", "formula"):
        setup = lambda m=method: prepare(m, FILTER, frames)
        tasks[method, "setup"] = setup
        tasks[method, "total"] = lambda f=setup: f()()
        tasks[method, "warm"] = setup()
    for engine in ("literal", "block", "auto"):
        tasks[engine, "total"] = lambda e=engine: native(e)
    rng = Random(155)
    keys = list(tasks)
    samples = {name: [] for name in keys}
    for trial in range(5):
        rng.shuffle(keys)
        for key in keys:
            fn = tasks[key]
            count = 1
            while True:
                start = perf_counter_ns()
                for _ in range(count):
                    result = fn()
                elapsed = perf_counter_ns()-start
                if (result() if key[1] == "setup" else result) != answers:
                    raise AssertionError((trial, key))
                del result
                if elapsed >= 250_000 or count >= 1024:
                    break
                count *= 2
            samples[key].append(elapsed / (1000*count))
    print(f"{sum(len(s) for s, _ in frames):,} bits, batch size {len(frames)}, median wall us")
    print("method       setup       total        warm")
    for m in ("scalar", "byte", "window", "formula", "literal", "block", "auto"):
        values = [f"{median(samples[m,p]):10.2f}" if (m,p) in samples else f"{'-':>10}"
                  for p in ("setup", "total", "warm")]
        print(f"{m:8}", *values)


def project(q):
    """Remove cells no step can read. Validate the original before any removal."""
    _request(replace(q, bits=""))
    if not isinstance(q.bits, str):
        _request(q)
    rows = q.table.split("_")

    def reach(sign):
        # Maximize signed displacement on the control graph. Stop transitions
        # have no subsequent read. A drifting cycle falls back to the clock.
        d = {q.start: 0}
        for _ in range(min(q.steps-1, len(rows))):
            nxt = d.copy()
            for state, x in d.items():
                row = rows[ord(state)-65]
                for j in (1, 4):
                    target = row[j+1]
                    if target != "Z":
                        y = x + (sign if row[j] == "R" else -sign)
                        nxt[target] = max(y, nxt.get(target, y))
            if d == nxt:
                return max(d.values())
            d = nxt
        return q.steps-1

    n = len(q.bits)
    i = min(n, max(0, -reach(-1)-q.offset))
    j = max(i, min(n, reach(1)+1-q.offset))
    if i == 0 and j == n:
        return q, 0  # run_many validates all unchanged digits in its usual pass.
    _request(q)
    omitted = q.bits.count("1", 0, i) + q.bits.count("1", j)
    return replace(q, bits=q.bits[i:j], offset=q.offset+i if j>i else 0), omitted


def summaries(binary, jobs, engine, plan=None):
    """Semantic summaries only. Work counters and budget failures can differ."""
    data = jobs if plan is None else [p[0] for p in plan]
    rows = run_many(binary, data, engine=engine, width=16)
    out = []
    for i, (q, r) in enumerate(zip(jobs, rows)):
        low, high, count = r.low, r.high, r.ones
        if plan is not None and q.bits:
            low = min(low, q.offset)
            high = max(high, q.offset+len(q.bits)-1)
            count += plan[i][1]
        out.append((r.steps, r.state, r.head, low, high, count))
    return out


def projection_trials(binary, frames):
    rng = Random(419)
    # Fresh tables, offsets spanning either read boundary and short budgets.
    tests = []
    for j in range(160):
        states = "ABCDE"[:1+j%5]
        table = "_".join("".join(rng.choice("01")+rng.choice("LR")+rng.choice(states+"Z")
                                 for _ in range(2)) for _ in states)
        offset = rng.choice((-100, -2, -1, 0, 1, 2, 100))
        tests.append(Query("mixed", table, frames[0][0][:j%33], offset,
                           rng.choice(states), rng.choice((0, 1, 2, 7, 89))))
    for side in (-1, 1):
        move = "L" if side < 0 else "R"
        tests.extend(Query("landing", f"1{move}A0{move}A", "1", side*t, steps=t)
                     for t in (0, 1, 7, 32))
        tests.append(Query("halt", f"1{move}Z0{move}Z", "101", side*1_000_000, steps=1 << 60))
    if summaries(binary, tests, "literal") != summaries(binary, tests, "auto", list(map(project, tests))):
        raise AssertionError("projected summaries differ")
    print(f"{len(tests)} projected summaries matched unmodified literal runs")
    marker = "_".join("0RA1R"+s for s in "BCDEFGHIJKLMNOPZ")
    streams = [format(rng.getrandbits(65519), "065519b").replace("1"*16, "1"*15+"0")
               + "0" + "1"*16 for _ in frames]
    groups = {
        "short budget": [Query("scan", tests[45+j].table, s, -32000, steps=257)
                         for j, (s, _) in enumerate(frames)],
        "bounded head": [Query("pair", "0RB1RB_1LA0LA", s, -32000, steps=262144)
                         for s, _ in frames],
        "marker scan": [query(marker, s, 0) for s in streams],
    }
    print("projected summaries, median wall ms, four queries per batch")
    for name, jobs in groups.items():
        expected = summaries(binary, jobs, "literal")
        if name == "marker scan" and any(row[:2] != (65536, "Z") for row in expected):
            raise AssertionError("unexpected marker position")
        keys = [(e, p) for e in ("literal", "auto") for p in ("original", "total", "warm")]
        samples = {k: [] for k in keys}
        setup = []
        for _ in range(5):
            t = perf_counter_ns()
            plan = list(map(project, jobs))
            setup.append((perf_counter_ns()-t)/1e6)
            rng.shuffle(keys)
            for engine, phase in keys:
                t = perf_counter_ns()
                p = None if phase == "original" else plan if phase == "warm" else list(map(project, jobs))
                result = summaries(binary, jobs, engine, p)
                samples[engine, phase].append((perf_counter_ns()-t)/1e6)
                del p
                if result != expected:
                    raise AssertionError((name, engine, phase))
        print(name, "seed bits kept", sum(len(p.bits) for p, _ in plan),
              "of", sum(len(q.bits) for q in jobs), f"setup {median(setup):.3f}")
        for e in ("literal", "auto"):
            print(e, *(f"{p} {median(samples[e,p]):.3f}" for p in ("original", "total", "warm")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        start = perf_counter_ns()
        binary = args.binary or build(Path(folder))
        if not args.binary:
            print(f"native build {(perf_counter_ns()-start)/1e9:.3f} s")
        check(binary)
        rng = Random(3194)
        # Periodic sensor levels with independent bit flips, different periods.
        frames = [("".join(str((i//p & 1) ^ (rng.randrange(16) == 0))
                           for i in range(65539)), q) for q, p in enumerate((7, 23, 39, 71))]
        measure(binary, frames)
        measure(binary, [("0101010", 1)])
        projection_trials(binary, frames)


if __name__ == "__main__":
    main()
