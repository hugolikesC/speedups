"""Sparse profile edits and broad input changes to an unsigned multiplier."""
from operator import and_, mul, or_, xor
from random import Random


# Fields are workers, prefetch per worker, timeout in ms, retries, retry delay
# in ms and log level. None inherits. The final pair in a pool gives its
# per-profile worker limit and per-attempt timeout limit.
_DEFAULTS = (4, 2, 30000, 1, 250, "info")
_POOLS = (
    ("dev",       (2, 1, 5000, 0, 0, "debug"),           (3, 8000)),
    ("review",    (3, None, 15000, None, None, None),    (4, 20000)),
    ("standard",  (None, None, None, 2, 500, None),      (8, 60000)),
    ("overnight", (12, 4, 60000, 3, 1000, "warn"),       (16, 120000)),
)
_JOBS = (
    ("thumbnail", (8, 4, 5000, None, None, None)),
    ("waveform",  (None, 2, 15000, None, None, None)),
    ("metadata",  (6, None, None, 0, None, None)),
    ("audio",     (None, 1, 60000, None, None, None)),
    ("subtitles", (2, None, None, 1, None, "info")),
    ("render",    (2, 1, 120000, 1, 1000, None)),
    ("package",   (None, 1, None, None, None, None)),
    ("archive",   (None, None, 60000, 3, 2000, None)),
)
_OPTIONS = ((1, 2, 4, 6, 8, 12, 16), (1, 2, 3, 4),
            (5000, 8000, 15000, 20000, 30000, 60000, 120000),
            (0, 1, 2, 3), (0, 100, 250, 500, 1000, 2000), ("debug", "info", "warn"))


def _override(local, inherited):
    return inherited if local is None else local


def _budget(timeout, retries, delay):
    return (1 + retries) * timeout + retries * delay


def _line(job, pool, workers, prefetch, timeout, retries, delay, level, depth, budget):
    text = (f"{job}@{pool} workers={workers} prefetch={prefetch} timeout_ms={timeout} "
            f"retries={retries} delay_ms={delay} level={level} "
            f"slots={depth} budget_ms={budget}\n")
    return text.encode("ascii")


def _profiles(rng):
    inputs, nodes, targets = [], [], []

    def record(fields):
        start = len(inputs)
        inputs.extend(fields)
        return tuple(range(start, len(inputs)))

    defaults = record(_DEFAULTS)
    pools = [record(row) for _, row, _ in _POOLS]
    jobs = [record(row) for _, row in _JOBS]
    local = [record(rng.choice(options) if rng.randrange(12) == 0 else None
                    for options in _OPTIONS) for _ in range(len(jobs) * len(pools))]
    caps = [record(pair) for _, _, pair in _POOLS]
    job_names = record(name for name, _ in _JOBS)
    pool_names = record(name for name, _, _ in _POOLS)

    def add(fn, *parents):
        index = len(inputs) + len(nodes)
        nodes.append((fn, parents))
        return index

    def layer(override, inherited):
        return tuple(add(_override, high, low) for high, low in zip(override, inherited))

    pool_settings = [layer(row, defaults) for row in pools]
    for j, job in enumerate(jobs):
        for p, pool in enumerate(pool_settings):
            base = layer(job, pool)
            w, f, t, r, d, level = layer(local[j * len(pools) + p], base)
            workers = add(min, w, caps[p][0])
            timeout = add(min, t, caps[p][1])
            depth = add(mul, workers, f)
            budget = add(_budget, timeout, r, d)
            targets.append(add(_line, job_names[j], pool_names[p], workers, f, timeout,
                               r, d, level, depth, budget))

    # Most actions edit a single deployment. Less frequently an operator
    # changes a shared setting, revises a cap or saves workers and prefetch together.
    frames = [{}]
    current = inputs.copy()
    for _ in range(79):
        action = rng.randrange(20)
        if action == 0:
            which = rng.randrange(2)
            index = rng.choice(caps)[which]
            field = (0, 2)[which]  # A pool caps worker count and timeout.
            edit = {index: rng.choice(_OPTIONS[field])}
        elif action == 1:
            w, f = rng.choice(local)[:2]
            edit = {w: rng.choice(_OPTIONS[0]), f: rng.choice(_OPTIONS[1])}
        else:
            if action == 2:
                row = defaults
            elif action < 5:
                row = rng.choice(pools)
            elif action < 8:
                row = rng.choice(jobs)
            else:
                row = rng.choice(local)
            field = rng.randrange(6)
            index = row[field]
            clear = action != 2 and current[index] is not None and rng.randrange(3) == 0
            edit = {index: None if clear else rng.choice(_OPTIONS[field])}
        for i, value in edit.items():
            current[i] = value
        frames.append(edit)
    return tuple(inputs), tuple(nodes), tuple(targets), frames


def _bits(a, b):
    return tuple((word >> i) & 1 for word in (a, b) for i in range(16))


def _multiplier(rng):
    # Directed carry and bit-order tests, then independent unsigned operands.
    vectors = [(0, 0), (65535, 65535), (65535, 7), (1, 65535),
               (32768, 32768), (0xAAAA, 0x5555), (0x5555, 0xAAAA)]
    vectors.extend((rng.getrandbits(16), rng.getrandbits(16)) for _ in range(57))
    initial = previous = _bits(*vectors[0])
    frames = [{}]
    for a, b in vectors[1:]:
        current = _bits(a, b)
        frames.append({i: bit for i, bit in enumerate(current) if bit != previous[i]})
        previous = current

    nodes = []

    def gate(op, left, right):
        index = len(initial) + len(nodes)
        nodes.append((op, (left, right)))
        return index

    def half(a, b):
        return gate(xor, a, b), gate(and_, a, b)

    def full(a, b, carry):
        partial, first = half(a, b)
        bit, second = half(partial, carry)
        return bit, gate(or_, first, second)

    # Add each shifted partial product. Bits below the shift are already final.
    acc = [gate(and_, i, 16) for i in range(16)]
    for shift in range(1, 16):
        row = [gate(and_, i, 16 + shift) for i in range(16)]
        result = acc[:shift]
        bit, carry = half(acc[shift], row[0])
        result.append(bit)
        for i in range(1, 16):
            column = shift + i
            if column == len(acc):
                # Only the first addition lacks an old bit at the top.
                # Later additions must include the preceding carry-out.
                bit, carry = half(row[i], carry)
            else:
                bit, carry = full(acc[column], row[i], carry)
            result.append(bit)
        result.append(carry)
        acc = result
    return initial, tuple(nodes), tuple(acc), frames


def cases(seed: int) -> dict[str, tuple]:
    return {"r-worker-profiles": _profiles(Random(seed)),
            "r-gate-multiplier": _multiplier(Random(seed))}
