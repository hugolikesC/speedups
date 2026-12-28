"""Panel maintenance using the structure of each expression."""


def _quotes(store, carts, edits):
    # Every line contributes to both an additive subtotal and a count of
    # unavailable lines. Keep even the subtotal of an unavailable cart.
    uses = {}
    get = store.get
    totals, missing, out = [], [], []
    for i, cart in enumerate(carts):
        total = absent = 0
        for key, units in cart:
            uses.setdefault(key, []).append((i, units))
            price = get(key)
            if price is None:
                absent += 1
            else:
                total += units * price
        totals.append(total)
        missing.append(absent)
        out.append(None if absent else total)

    frames = [tuple(out)]
    for key, price in edits:
        lines = uses.get(key)
        old = get(key)
        if not lines or old == price:
            frames.append(frames[-1])
            continue
        store[key] = price
        delta = (price or 0) - (old or 0)
        change = (price is None) - (old is None)
        for i, units in lines:
            totals[i] += units * delta
            if change:
                missing[i] += change
            out[i] = None if missing[i] else totals[i]
        frames.append(tuple(out))
    return tuple(frames)


def _trips(store, jobs, edits):
    # A bucket is a sparse ordered set. Repeated visits and cycles put each
    # job in a bucket only once. Reading a missing stop also registers it.
    buckets = {}
    register = buckets.setdefault
    read = store.get

    def follow(i):
        stop, limit = jobs[i]
        elapsed = 0
        for _ in range(limit):
            register(stop, {})[i] = None
            leg = read(stop)
            if leg is None:
                break
            stop, minutes = leg
            elapsed += minutes
        return stop, elapsed

    out = [follow(i) for i in range(len(jobs))]
    frames = [tuple(out)]
    for key, leg in edits:
        if read(key) == leg:
            frames.append(frames[-1])
            continue
        store[key] = leg
        # Consume this subscription list. Fresh traversals install the new
        # one, including every job that still reaches this stop.
        pending = buckets.pop(key, None)
        if pending:
            for i in pending:
                out[i] = follow(i)
            frames.append(tuple(out))
        else:
            frames.append(frames[-1])
    return tuple(frames)


def _blend(read, layers, left=255, partial=False):
    # Bias the numerator once, delaying division until the front is added.
    num = 127
    for key in layers:
        pair = read(key)
        if pair is not None:
            gray, opacity = pair
            used = (left * opacity + 127) // 255
            num += used * gray
            left -= used
            if left == 0:
                break
    return (num if partial else num // 255), 255 - left


def _overlay(store, head, tails, edits):
    read = store.get
    by_opacity = {}

    def frame():
        gray, opacity = read(head) or (0, 0)
        if opacity == 255:
            return ((gray, 255),) * len(tails)
        terms = by_opacity.get(opacity)
        if terms is None:
            left = 255 - opacity
            terms = [_blend(read, row, left, True) for row in tails]
            by_opacity[opacity] = terms
        front = gray * opacity
        return tuple(((front + num) // 255, alpha) for num, alpha in terms)

    frames = [frame()]
    for key, pair in edits:
        if read(key) == pair:
            frames.append(frames[-1])
            continue
        store[key] = pair
        if key != head:
            by_opacity.clear()
        frames.append(frame())
    return tuple(frames)


def _pixels(store, jobs, edits):
    if len(jobs) > 1 and jobs[0]:
        head = jobs[0][0]
        if all(row and row[0] == head for row in jobs):
            tails = [row[1:] for row in jobs]
            if all(head not in tail for tail in tails):
                return _overlay(store, head, tails, edits)

    # Fixed layer lists are a safe dependency superset even behind opacity.
    users = {}
    read = store.get
    out = []
    for i, layers in enumerate(jobs):
        for key in layers:
            rows = users.setdefault(key, [])
            if not rows or rows[-1] != i:
                rows.append(i)
        out.append(_blend(read, layers))
    frames = [tuple(out)]
    for key, pair in edits:
        rows = users.get(key)
        if not rows or read(key) == pair:
            frames.append(frames[-1])
            continue
        store[key] = pair
        for i in rows:
            out[i] = _blend(read, jobs[i])
        frames.append(tuple(out))
    return tuple(frames)


def competitor(payload):
    kind, initial, jobs, edits = payload
    table = dict(initial)
    if kind == "quote":
        return _quotes(table, jobs, edits)
    if kind == "trip":
        return _trips(table, jobs, edits)
    return _pixels(table, jobs, edits)
