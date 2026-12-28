"""Evaluate ordered panels with one future wakeup per changing trace."""


def _timeline(table, edits):
    """Tag a value with the date of its next different write, if any."""
    previous = {}
    plan = [Ellipsis] * len(edits)
    for t, (key, value) in enumerate(edits):
        last = previous.get(key)
        if last is None:
            old = table.get(key)
            if old == value:
                continue
            table[key] = [t, old]
        else:
            old = plan[last]
            if old == value:
                continue
            plan[last] = [t, old]
        previous[key] = t
        plan[t] = value
    return plan


def _paths(table, jobs, edits, trips):
    plan = _timeline(table, edits)
    read = table.get
    end = len(edits)
    root = (end,)
    due = [None] * end

    # A node holds the state just before a read that shortens the
    # deadline of the prefix. Its parent always expires strictly later.
    def follow(i, node, stop, hops, minutes):
        deadline = node[0]
        seen = {} if hops > len(table) else None
        while hops > 0:
            if seen is not None:
                first = seen.get(stop)
                if first is not None:
                    cycles, hops = divmod(hops, first[0] - hops)
                    minutes += cycles * (minutes - first[1])
                    seen = None
                    if not hops:
                        break
                else:
                    seen[stop] = hops, minutes
            leg = read(stop)
            if type(leg) is list:
                t, leg = leg
                if t < deadline:
                    node = (t, i, node, stop, hops, minutes)
                    deadline = t
            if leg is None:
                break
            stop, duration = leg
            minutes += duration
            hops -= 1
        if deadline < end:
            if due[deadline] is None:
                due[deadline] = [node]
            else:
                due[deadline].append(node)
        return stop, minutes

    def blend(i, node, pos, left, total):
        deadline = node[0]
        row = jobs[i]
        for j in range(pos, len(row)):
            sample = read(row[j])
            if type(sample) is list:
                t, sample = sample
                if t < deadline:
                    node = (t, i, node, j, left, total)
                    deadline = t
            if sample is not None:
                gray, opacity = sample
                used = (left * opacity + 127) // 255
                total += gray * used
                left -= used
                if not left:
                    break
        if deadline < end:
            if due[deadline] is None:
                due[deadline] = [node]
            else:
                due[deadline].append(node)
        return total // 255, 255 - left

    if trips:
        run = follow
        out = [run(i, root, start, hops, 0) for i, (start, hops) in enumerate(jobs)]
    else:
        run = blend
        out = [run(i, root, 0, 255, 127) for i in range(len(jobs))]

    frames = [tuple(out)]
    for t, (key, _) in enumerate(edits):
        cell = plan[t]
        if cell is not Ellipsis:
            table[key] = cell
        pending = due[t]
        if not pending:
            frames.append(frames[-1])
            continue
        changed = False
        for _, i, parent, x, y, z in pending:
            result = run(i, parent, x, y, z)
            if result != out[i]:
                out[i] = result
                changed = True
        due[t] = None
        frames.append(tuple(out) if changed else frames[-1])
    return tuple(frames)


def _quotes(table, jobs, edits):
    # A fixed linear expression needs only one coefficient per live input.
    totals, missing, out = [], [], []
    read = table.get
    for key, _ in edits:
        value = read(key)
        if type(value) is not list:
            table[key] = [value, {}]
    for i, cart in enumerate(jobs):
        total = absent = 0
        for key, units in cart:
            price = read(key)
            if type(price) is list:
                price, bucket = price
                amount = bucket.get(i)
                bucket[i] = units if amount is None else amount + units
                if price is None:
                    absent += amount is None
                    continue
            elif price is None:
                # Permanently unavailable. Drop any earlier subscriptions.
                for prior, _ in cart:
                    if prior == key:
                        break
                    cell = read(prior)
                    if type(cell) is list:
                        cell[1].pop(i, None)
                absent = 1
                break
            total += units * price
        totals.append(total)
        missing.append(absent)
        out.append(None if absent else total)

    frames = [tuple(out)]
    for key, price in edits:
        cell = table[key]
        old, bucket = cell
        if not bucket or old == price:
            frames.append(frames[-1])
            continue
        cell[0] = price
        delta = (price or 0) - (old or 0)
        change = (price is None) - (old is None)
        changed = False
        for i, units in bucket.items():
            totals[i] += units * delta
            if change:
                missing[i] += change
            result = None if missing[i] else totals[i]
            if result != out[i]:
                out[i] = result
                changed = True
        frames.append(tuple(out) if changed else frames[-1])
    return tuple(frames)


def _overlay(table, head, tails, edits):
    # Cache the suffix transform per incoming coverage. Only tail keys
    # written in this batch need an inverse map.
    users = {key: None for key, _ in edits if key != head}
    if users:
        for i, row in enumerate(tails):
            for key in row:
                if key in users:
                    if users[key] is None:
                        users[key] = {i}
                    else:
                        users[key].add(i)
    read = table.get
    terms = {}
    panels = {}

    def suffix(row, left):
        total = 127
        for key in row:
            sample = read(key)
            if sample is not None:
                gray, opacity = sample
                used = (left * opacity + 127) // 255
                total += gray * used
                left -= used
                if not left:
                    break
        return total, 255 - left

    def render(pair):
        cached = panels.get(pair)
        if cached is not None:
            return cached
        gray, opacity = pair
        if opacity == 255:
            frame = ((gray, 255),) * len(tails)
        else:
            left = 255 - opacity
            entry = terms.get(opacity)
            if entry is None:
                rows = [suffix(row, left) for row in tails]
                terms[opacity] = rows, set()
            else:
                rows, dirty = entry
                for i in dirty:
                    rows[i] = suffix(tails[i], left)
                dirty.clear()
            front = gray * opacity
            frame = tuple([((front + total) // 255, alpha) for total, alpha in rows])
        panels[pair] = frame
        return frame

    pair = read(head) or (0, 0)
    frame = render(pair)
    frames = [frame]
    for key, value in edits:
        if key == head:
            pair = value or (0, 0)
            frame = render(pair)
        elif users[key] and read(key) != value:
            table[key] = value
            affected = users[key]
            panels.clear()
            gray, opacity = pair
            for a, (_, dirty) in terms.items():
                if a != opacity:
                    dirty.update(affected)
            if opacity != 255:
                rows, _ = terms[opacity]
                out = list(frame)
                front = gray * opacity
                for i in affected:
                    total, alpha = rows[i] = suffix(tails[i], 255 - opacity)
                    out[i] = (front + total) // 255, alpha
                frame = tuple(out)
            panels[pair] = frame
        frames.append(frame)
    return tuple(frames)


def improved(payload):
    """Return the initial panel and the panel after every edit."""
    kind, initial, jobs, edits = payload
    if not jobs:
        return ((),) * (len(edits) + 1)
    table = dict(initial)
    if kind == "quote":
        return _quotes(table, jobs, edits)
    if kind == "pixel" and len(jobs) > 1 and jobs[0]:
        head = jobs[0][0]
        if all(row and row[0] == head for row in jobs) and any(
                key == head for key, _ in edits):
            tails = [row[1:] for row in jobs]
            if all(head not in row for row in tails):
                return _overlay(table, head, tails, edits)
    return _paths(table, jobs, edits, kind == "trip")
