"""Publish an ordered panel of derived values after each point edit."""

from random import Random


def _quote(read, cart):
    cents = 0
    for item, quantity in cart:
        price = read(item)
        if price is None:
            return None
        cents += quantity * price
    return cents


def _trip(read, job):
    stop, limit = job
    minutes = 0
    for _ in range(limit):
        leg = read(stop)
        if leg is None:
            break
        stop, duration = leg
        minutes += duration
    return stop, minutes


def _pixel(read, layers):
    left = 255
    total = 0
    for key in layers:
        sample = read(key)
        if sample is not None:
            gray, opacity = sample
            used = (left * opacity + 127) // 255
            total += used * gray
            left -= used
            if not left:
                break
    return (total + 127) // 255, 255 - left


def _open(payload):
    kind, initial, jobs, changes = payload
    compute = {'quote': _quote, 'trip': _trip, 'pixel': _pixel}[kind]
    return compute, dict(initial), jobs, iter(changes)


def _finish(frames, compute, store, jobs, changes):
    read = store.get
    for key, value in changes:
        if read(key) == value:
            frames.append(frames[-1])
            continue
        if value is None:
            del store[key]
        else:
            store[key] = value
        frames.append(tuple(compute(read, job) for job in jobs))
    return tuple(frames)


def direct(payload):
    compute, store, jobs, changes = _open(payload)
    read = store.get
    first = tuple(compute(read, job) for job in jobs)
    return _finish([first], compute, store, jobs, changes)


def strong(payload):
    """Cache the exact read set per result and filter globally irrelevant edits."""
    compute, store, jobs, changes = _open(payload)
    read = store.get
    deps = []
    values = []

    def observe(key):
        seen.add(key)
        return read(key)

    for job in jobs:
        seen = set()
        values.append(compute(observe, job))
        deps.append(seen)
    possible = set().union(*deps)
    frames = [tuple(values)]
    dense = False
    for key, value in changes:
        if read(key) == value:
            frames.append(frames[-1])
            continue
        if value is None:
            del store[key]
        else:
            store[key] = value
        if key not in possible:
            frames.append(frames[-1])
            continue
        count = 0
        for i, seen in enumerate(deps):
            if key in seen:
                seen.clear()
                values[i] = compute(observe, jobs[i])
                possible.update(seen)
                count += 1
        frames.append(tuple(values) if count else frames[-1])
        if count == len(jobs) and dense:
            return _finish(frames, compute, store, jobs, changes)
        dense = count == len(jobs)
    return tuple(frames)


def optimized(payload):
    """Index reads by address, using the output positions as bit numbers."""
    compute, store, jobs, changes = _open(payload)
    read = store.get
    watchers = {}
    values = []

    def observe(key):
        watchers[key] = watchers.get(key, 0) | bit
        return read(key)

    for i, job in enumerate(jobs):
        bit = 1 << i
        values.append(compute(observe, job))

    frames = [tuple(values)]
    full = (1 << len(jobs)) - 1
    credit = 2 * len(jobs)
    dense = False
    for key, value in changes:
        if read(key) == value:
            frames.append(frames[-1])
            continue
        if value is None:
            del store[key]
        else:
            store[key] = value
        dirty = watchers.get(key, 0)
        if not dirty:
            frames.append(frames[-1])
            continue
        if dirty == full and dense:
            frames.append(tuple(compute(read, job) for job in jobs))
            return _finish(frames, compute, store, jobs, changes)
        dense = dirty == full
        # Stale edges only over-invalidate. Periodically retrace all slots,
        # including those that have not been touched since the last rebuild.
        credit -= dirty.bit_count()
        if credit < 0:
            watchers.clear()
            dirty = full
            credit = 2 * len(jobs)
        while dirty:
            bit = dirty & -dirty
            dirty ^= bit
            i = bit.bit_length() - 1
            values[i] = compute(observe, jobs[i])
        frames.append(tuple(values))
    return tuple(frames)


def label():
    return ('Update shopping cart totals after catalog price changes',
            'Follow bus routes after travel times and connections change',
            'Composite grayscale pixels as layer samples change',
            'Change a shared overlay that affects every pixel')


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    base = 10000000 + pick(9000000)
    keys = tuple(base + 1009 * i for i in range(640))

    def price():
        return 10 + pick(990)

    def leg():
        return keys[pick(512)], 1 + pick(25)

    def sample():
        return pick(256), (64, 128, 192, 255)[pick(4)]

    catalog = tuple((k, price()) for k in keys[:512])
    carts = tuple(tuple((keys[pick(512)], 1 + pick(5)) for _ in range(2 + pick(3)))
                  for _ in range(96))
    # Mix catalog-wide edits with edits focused on the current panel.
    prices = tuple((carts[pick(96)][0][0] if pick(3) else keys[pick(512)],
                    None if pick(10) == 0 else price()) for _ in range(96))

    routes = tuple((k, leg()) for k in keys[:480])
    trips = tuple((keys[pick(512)], 2 + pick(3)) for _ in range(96))
    links = tuple((trips[pick(96)][0] if pick(3) else keys[pick(512)],
                   None if pick(8) == 0 else leg()) for _ in range(96))

    palette = tuple((k, sample()) for k in keys[:600])
    pixels = tuple(tuple(keys[pick(640)] for _ in range(3)) for _ in range(80))
    edits = tuple((pixels[pick(80)][0] if pick(3) else keys[pick(640)], sample())
                  for _ in range(80))

    shared = keys[0]
    overlay = tuple((shared, keys[1 + pick(150)], keys[1 + pick(150)])
                    for _ in range(40))
    global_edits = tuple((shared, sample()) for _ in range(40))

    return {
        'first': ('quote', catalog, carts, prices),
        'second': ('trip', routes, trips, links),
        'third': ('pixel', palette, pixels, edits),
        'adverse': ('pixel', palette[:151], overlay, global_edits),
    }
