"""Incremental ordered views using operation-specific change records."""

from collections import defaultdict


def _basket(table, views, edits):
    # Products have static uses. Promotion uses follow the current products.
    sold = defaultdict(list)
    discounts = defaultdict(dict)
    totals = []
    serial = 0
    for j, basket in enumerate(views):
        amount = 0
        for item, quantity in basket:
            price, rule = table[item]
            minimum, rate = table[rule]
            gross = price * quantity
            amount += gross
            if quantity >= minimum:
                amount -= gross * rate // 100
            sold[item].append((serial, j, quantity))
            discounts[rule][serial] = (j, quantity, gross)
            serial += 1
        totals.append(amount)
    snapshot = tuple(totals)
    history = [snapshot]
    hot = None
    for slot, new in edits:
        old = table[slot]
        if old != new:
            table[slot] = new
            lines = discounts.get(slot)
            products = sold.get(slot)
            if hot != slot:
                hot = None
                # A dense discount fan-out can share its undiscounted basis.
                if lines and not products and 2 * len(lines) >= len(views):
                    hot = slot
                    basis = list(snapshot)
                    threshold, rate = old
                    for j, qty, gross in lines.values():
                        if qty >= threshold:
                            basis[j] += gross * rate // 100
                    seen = {old: snapshot}
            if hot == slot:
                cached = seen.get(new)
                if cached is None:
                    totals = basis.copy()
                    threshold, rate = new
                    for j, qty, gross in lines.values():
                        if qty >= threshold:
                            totals[j] -= gross * rate // 100
                    cached = seen[new] = tuple(totals)
                snapshot = cached
            elif lines or products:
                totals = list(snapshot)
                # Apply this record's rule change before any product change.
                if lines:
                    a, b = old
                    c, d = new
                    for j, qty, gross in lines.values():
                        if qty >= a:
                            totals[j] += gross * b // 100
                        if qty >= c:
                            totals[j] -= gross * d // 100
                if products:
                    price, rule = old
                    revised, target = new
                    a, b = table[rule]
                    c, d = table[target]
                    before, after = discounts[rule], discounts[target]
                    for serial, j, qty in products:
                        del before[serial]
                        gross = revised * qty
                        after[serial] = (j, qty, gross)
                        change = gross - price * qty
                        if qty >= a:
                            change += price * qty * b // 100
                        if qty >= c:
                            change -= gross * d // 100
                        totals[j] += change
                snapshot = tuple(totals)
        history.append(snapshot)
    return tuple(history)


def _keypad(table, views, edits):
    # Each path stores the actual transition indices, including repetitions.
    routes = []
    users = [set() for _ in table]
    answers = []
    for j, keys in enumerate(views):
        state = 0
        path = []
        for key in keys:
            slot = 4 * state + key
            users[slot].add(j)
            path.append(slot)
            state = table[slot]
        routes.append(path)
        answers.append(state)
    snapshot = tuple(answers)
    history = [snapshot]
    for slot, new in edits:
        if table[slot] != new:
            table[slot] = new
            changed = False
            for j in users[slot]:
                path = routes[j]
                if slot not in path:  # an old path may have registered this view
                    continue
                # Before the first occurrence no transition can have changed.
                pos = path.index(slot) + 1
                state = new
                for key in views[j][pos:]:
                    edge = 4 * state + key
                    if path[pos] != edge:
                        users[edge].add(j)
                        path[pos] = edge
                    pos += 1
                    state = table[edge]
                if state != answers[j]:
                    answers[j] = state
                    changed = True
            if changed:
                snapshot = tuple(answers)
        history.append(snapshot)
    return tuple(history)


def _grid(table, views):
    width = table[0]
    # Immutable chains allocate one node per nonzero coefficient.
    incidence = [None] * len(table)
    numerators = []
    for j, (x, y) in enumerate(views):
        dx, dy = x & 3, y & 3
        i = 1 + width * (y >> 2) + (x >> 2)
        a = (4 - dx) * (4 - dy)
        incidence[i] = j, a, incidence[i]
        value = 8 + a * table[i]
        if dx:
            b = dx * (4 - dy)
            incidence[i + 1] = j, b, incidence[i + 1]
            value += b * table[i + 1]
        if dy:
            i += width
            c = (4 - dx) * dy
            incidence[i] = j, c, incidence[i]
            value += c * table[i]
            if dx:
                d = dx * dy
                incidence[i + 1] = j, d, incidence[i + 1]
                value += d * table[i + 1]
        numerators.append(value)
    return incidence, numerators, [v >> 4 for v in numerators]


def _height(table, views, edits):
    incidence, raw, answers = _grid(table, views)
    snapshot = tuple(answers)
    history = [snapshot]
    for slot, new in edits:
        delta = new - table[slot]
        if delta:
            table[slot] = new
            if slot == 0:
                incidence, raw, answers = _grid(table, views)
                snapshot = tuple(answers)
            elif incidence[slot]:
                node = incidence[slot]
                while node:
                    j, weight, node = node
                    raw[j] += delta * weight
                    answers[j] = raw[j] >> 4
                snapshot = tuple(answers)
        history.append(snapshot)
    return tuple(history)


def competitor(payload):
    kind, initial, views, edits = payload
    if kind == "basket":
        return _basket(list(initial), views, edits)
    if kind == "keypad":
        return _keypad(list(initial), views, edits)
    if kind == "height":
        return _height(list(initial), views, edits)
    raise ValueError(kind)
