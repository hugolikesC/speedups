"""Screen independent constraints using a short list of current-row witnesses."""

from operator import length_hint


def _learn(models, group, size, remaining):
    # Only rejection needs a position. Tuple iterators know the remaining
    # length. A poor hint can affect priority but cannot certify a result.
    tail = -1 - length_hint(remaining)
    head = size + tail
    if head < 0:
        return
    model = models.get(group)
    if model is None:
        if len(models) == 32:
            models.clear()
        model = models[group] = ([], {})
    probes, ambiguous = model
    if head in probes or tail in probes:
        return
    if len(probes) - len(ambiguous) // 2 >= 8:
        probes.clear()
        ambiguous.clear()
    # Try both hypotheses until a rejection separates them.
    probes.extend((head, tail))
    ambiguous[head] = tail
    ambiguous[tail] = head


def _resolve(probes, ambiguous, hit, size):
    other = ambiguous.get(hit)
    if other is not None and abs(other - hit) != size:
        probes.remove(other)
        del ambiguous[hit], ambiguous[other]


def _stock(rows):
    answers = []
    models = {}
    credit = 16
    for group, qty, parts in rows:
        if not credit:
            for stock, held, units in parts:
                if held + qty * units > stock:
                    break
            else:
                answers.append(True)
                continue
            answers.append(False)
            continue

        n = len(parts)
        probes, ambiguous = models.get(group, ((), None))
        for i in probes:
            if -n <= i < n:
                stock, held, units = parts[i]
                if held + qty * units > stock:
                    break
        else:
            credit -= 1
            scan = iter(parts)
            for stock, held, units in scan:
                if held + qty * units > stock:
                    if credit:
                        _learn(models, group, n, scan)
                    break
            else:
                answers.append(True)
                continue
            answers.append(False)
            continue
        if ambiguous:
            _resolve(probes, ambiguous, i, n)
        if credit < 16:
            credit += 1
        answers.append(False)
    return tuple(answers)


def _meeting(rows):
    answers = []
    models = {}
    credit = 16
    for group, (start, end), bookings in rows:
        n = len(bookings)
        probes, ambiguous = models.get(group, ((), None))
        for i in probes:
            if -n <= i < n:
                left, right = bookings[i]
                if left < end and right > start:
                    break
        else:
            if credit:
                credit -= 1
                if not credit:
                    models.clear()
            scan = iter(bookings)
            for left, right in scan:
                if left < end and right > start:
                    if credit:
                        _learn(models, group, n, scan)
                    break
            else:
                answers.append(True)
                continue
            answers.append(False)
            continue
        if ambiguous:
            _resolve(probes, ambiguous, i, n)
        if credit < 16:
            credit += 1
        answers.append(False)
    return tuple(answers)


def _fixture(rows):
    answers = []
    models = {}
    credit = 16
    for group, (x, y, radius), pins in rows:
        n = len(pins)
        lo, hi = x - radius, x + radius
        probes, ambiguous = models.get(group, ((), None))
        for i in probes:
            if -n <= i < n:
                a, b, r = pins[i]
                if a - r < hi and a + r > lo:
                    dx, dy, gap = a - x, b - y, radius + r
                    if dx * dx + dy * dy < gap * gap:
                        break
        else:
            if credit:
                credit -= 1
                if not credit:
                    models.clear()
            scan = iter(pins)
            for a, b, r in scan:
                # Strict horizontal overlap is necessary for a collision.
                if a - r < hi and a + r > lo:
                    dx, dy, gap = a - x, b - y, radius + r
                    if dx * dx + dy * dy < gap * gap:
                        if credit:
                            _learn(models, group, n, scan)
                        break
            else:
                answers.append(True)
                continue
            answers.append(False)
            continue
        if ambiguous:
            _resolve(probes, ambiguous, i, n)
        if credit < 16:
            credit += 1
        answers.append(False)
    return tuple(answers)


def competitor(payload):
    kind, rows = payload
    if kind == "stock":
        return _stock(rows)
    if kind == "meeting":
        return _meeting(rows)
    if kind == "fixture":
        return _fixture(rows)
    raise ValueError("unknown constraint family")
