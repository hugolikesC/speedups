"""Batch view maintenance with projected dependencies and exact integer updates."""

from bisect import bisect_right
from itertools import zip_longest
from operator import itemgetter
from struct import Struct


def _compile_discounts(groups, table, snapshot, old):
    """For one threshold, pack one gross amount per basket per column."""
    n = len(snapshot)
    if 2 * sum(map(len, groups.values())) < n:
        return None
    minimum, rate = old
    rows = [[] for _ in snapshot]
    base = list(snapshot)
    count = 0
    for item, lines in groups.items():
        price = table[item][0]
        for j, qty in lines:
            if qty >= minimum:
                gross = price * qty
                if gross < 0 or gross * 100 >= 1 << 30:
                    return None
                rows[j].append(gross)
                base[j] += gross * rate // 100
                count += 1
    if not count or n * max(map(len, rows)) > 4 * count:
        return None
    if any(total < sum(row) or total >= 1 << 64
           for total, row in zip(base, rows)):
        return None

    layout = Struct(f'<{n}Q')
    original = int.from_bytes(layout.pack(*base), 'little')
    columns = tuple(int.from_bytes(layout.pack(*column), 'little')
                    for column in zip_longest(*rows, fillvalue=0))
    mask = int.from_bytes(b'\xff\xff\xff\xff\x00\x00\x00\x00' * n, 'little')

    def apply(percent):
        result = original
        multiplier = 42949673 * percent
        for column in columns:
            result -= ((column * multiplier) >> 32) & mask
        return layout.unpack(result.to_bytes(layout.size, 'little'))

    return apply


def _basket(table, views, edits):
    # The write set is a conservative index filter, independent of edit order.
    rules = dict.fromkeys(map(itemgetter(0), edits))
    products = {}
    answers = []
    for j, basket in enumerate(views):
        total = 0
        for item, qty in basket:
            price, rule = table[item]
            minimum, rate = table[rule]
            gross = price * qty
            total += gross
            if qty >= minimum:
                total -= gross * rate // 100
            if item in rules or rule in rules:
                group = products.get(item)
                if group is None:
                    group = products[item] = []
                    if rule in rules:
                        if rules[rule] is None:
                            rules[rule] = {}
                        rules[rule][item] = group
                group.append((j, qty))
        answers.append(total)

    snapshot = tuple(answers)
    history = [snapshot]
    last = None
    memo = packed = threshold = None
    for slot, new in edits:
        old = table[slot]
        if new == old:
            history.append(snapshot)
            continue
        lines, users = products.get(slot), rules[slot]
        if slot != last:
            last = slot
            memo = packed = threshold = None
            if users and not lines:
                memo = {old: snapshot}
        elif memo is not None:
            saved = memo.get(new)
            if saved is None and old[0] == new[0] and 0 <= new[1] <= 100:
                if threshold != new[0]:
                    threshold = new[0]
                    packed = _compile_discounts(users, table, snapshot, old)
                if packed is not None and threshold == new[0]:
                    saved = memo[new] = packed(new[1])
            if saved is not None:
                table[slot] = new
                snapshot = saved
                history.append(snapshot)
                continue

        if users or lines:
            totals = list(snapshot)
            # Change the rule first at the previous prices, even for self-use.
            if users:
                a, b = old
                c, d = new
                for item, entries in users.items():
                    price = table[item][0]
                    for j, qty in entries:
                        gross = price * qty
                        if qty >= a:
                            totals[j] += gross * b // 100
                        if qty >= c:
                            totals[j] -= gross * d // 100
            table[slot] = new
            if lines:
                price, rule = old
                revised, target = new
                a, b = table[rule]
                c, d = table[target]
                if rule != target:
                    if rule in rules:
                        del rules[rule][slot]
                    if target in rules:
                        if rules[target] is None:
                            rules[target] = {}
                        rules[target][slot] = lines
                for j, qty in lines:
                    delta = (revised - price) * qty
                    if qty >= a:
                        delta += price * qty * b // 100
                    if qty >= c:
                        delta -= revised * qty * d // 100
                    totals[j] += delta
            snapshot = tuple(totals)
            if memo is not None:
                memo[new] = snapshot
        else:
            table[slot] = new
        history.append(snapshot)
    return tuple(history)


def _keypad(table, views, edits):
    # One byte per read. Large alphabets use tags plus exact verification.
    wide = len(table) > 256
    if wide:
        codes = dict.fromkeys(map(itemgetter(0), edits))
        for i, slot in enumerate(codes):
            codes[slot] = 1 + i % 255
    path = [] if wide else bytearray()
    ends, answers = [], []
    for keys in views:
        state = 0
        for key in keys:
            edge = 4 * state + key
            path.append(edge)
            state = table[edge]
        ends.append(len(path))
        answers.append(state)
    stream = b''.join(views)
    tags = bytearray(codes.get(e, 0) for e in path) if wide else path
    find = tags.find
    snapshot = tuple(answers)
    history = [snapshot]
    for slot, new in edits:
        if table[slot] != new:
            table[slot] = new
            changed = False
            code = codes[slot] if wide else slot
            stop = 0
            pos = find(code)
            while pos != -1:
                if wide and path[pos] != slot:
                    pos = find(code, pos + 1)
                    continue
                if pos >= stop:
                    j = bisect_right(ends, pos)
                    stop = ends[j]
                state = new
                pos += 1
                while pos < stop:
                    edge = 4 * state + stream[pos]
                    if edge == path[pos]:
                        # Routes meet. Resume searching here for the next use.
                        break
                    path[pos] = edge
                    if wide:
                        tags[pos] = codes.get(edge, 0)
                    state = table[edge]
                    pos += 1
                if pos == stop and state != answers[j]:
                    answers[j] = state
                    changed = True
                pos = find(code, pos)
            if changed:
                snapshot = tuple(answers)
        history.append(snapshot)
    return tuple(history)


def _grid(table, views, postings):
    width = table[0]
    raw = []
    for j, (x, y) in enumerate(views):
        i = 1 + (y >> 2) * width + (x >> 2)
        k = i + width
        dx, dy = x & 3, y & 3
        d = dx * dy
        b = (dx << 2) - d
        c = (dy << 2) - d
        a = 16 - b - c - d
        raw.append(8 + a * table[i] + b * table[i+1] +
                   c * table[k] + d * table[k+1])
        if i in postings:
            postings[i] = j, a, postings[i]
        if b and i + 1 in postings:
            postings[i+1] = j, b, postings[i+1]
        if c and k in postings:
            postings[k] = j, c, postings[k]
        if d and k + 1 in postings:
            postings[k+1] = j, d, postings[k+1]
    return raw, [v >> 4 for v in raw]


def _height(table, views, edits):
    postings = dict.fromkeys(map(itemgetter(0), edits), ())
    raw, answers = _grid(table, views, postings)
    snapshot = tuple(answers)
    history = [snapshot]
    for slot, new in edits:
        delta = new - table[slot]
        if delta:
            table[slot] = new
            if slot == 0:
                postings = dict.fromkeys(postings, ())
                raw, answers = _grid(table, views, postings)
                snapshot = tuple(answers)
            elif postings[slot]:
                changed = False
                node = postings[slot]
                while node:
                    j, weight, node = node
                    raw[j] += weight * delta
                    rounded = raw[j] >> 4
                    if rounded != answers[j]:
                        answers[j] = rounded
                        changed = True
                if changed:
                    snapshot = tuple(answers)
        history.append(snapshot)
    return tuple(history)


def improved(payload):
    kind, initial, views, edits = payload
    edits = tuple(edits)
    if kind == 'basket':
        return _basket(list(initial), views, edits)
    if kind == 'keypad':
        return _keypad(list(initial), views, edits)
    if kind == 'height':
        return _height(list(initial), views, edits)
    raise ValueError(kind)
