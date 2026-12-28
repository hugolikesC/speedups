"""Admit recurring, costly failures to a shared list of checks."""

from operator import le, length_hint


class _Shared:
    """Learn only on fallback scans. Hits leave the active set alone."""

    __slots__ = ("width", "budget", "seen", "front", "remaining")

    def __init__(self, width):
        self.width = width
        self.budget = width.bit_length()
        self.seen = {}
        self.front = []
        self.remaining = 2 * self.budget

    def observe(self, rank=0, rule=None):
        # Only searches reaching this method age the group. An admitted
        # rule is tested on at most two budgets of these searches.
        if not self.remaining:
            self.front.clear()
            self.seen.clear()
            self.remaining = 2 * self.budget
        self.remaining -= 1
        if self.budget <= rank <= self.width:
            if rank not in self.seen:
                self.seen[rank] = rule
            elif self.seen[rank] == rule:
                self.front.append(rule)
                self.seen[rank] = None


def _messages(phrases, rows):
    width = len(phrases)
    pool = _Shared(width)
    front = pool.front
    primary, backup = {}, {}
    get = primary.get
    out = []
    for source, text in rows:
        rule = get(source)
        if rule is not None:
            if rule in text:
                out.append(False)
                continue
            spare = backup.get(source)
            if spare is not None and spare in text:
                primary[source], backup[source] = spare, rule
                out.append(False)
                continue
        scan = iter(phrases)
        for candidate in front:
            hit = next(scan)
            if hit in text:
                break
            if candidate in text:
                hit = candidate
                break
        else:
            for hit in scan:
                if hit in text:
                    pool.observe(width - length_hint(scan, -1), hit)
                    break
            else:
                pool.observe()
                out.append(True)
                continue
        if rule is None:
            primary[source] = hit
        else:
            backup[source] = hit
        out.append(False)
    return tuple(out)


def _disk(planes):
    """A negative radius disables this sufficient test for acceptance."""
    radius2 = None
    for a, b, c in planes:
        if c < 0:
            return -1
        norm2 = a*a + b*b
        if norm2:
            bound = (c*c) // norm2
            if radius2 is None or bound < radius2:
                radius2 = bound
    return radius2


def _points(planes, rows):
    radius2 = _disk(planes)
    if radius2 is None:
        return (True,) * len(rows)
    width = len(planes)
    pool = _Shared(width)
    front = pool.front
    primary, backup = {}, {}
    get = primary.get
    out = []
    for source, (x, y) in rows:
        rule = get(source)
        if rule is not None:
            a, b, c = rule
            if a*x + b*y > c:
                out.append(False)
                continue
        if radius2 >= 0 and x*x + y*y <= radius2:
            out.append(True)
            continue
        if rule is not None:
            spare = backup.get(source)
            if spare is not None:
                a, b, c = spare
                if a*x + b*y > c:
                    primary[source], backup[source] = spare, rule
                    out.append(False)
                    continue
        scan = iter(planes)
        for candidate in front:
            hit = next(scan)
            a, b, c = hit
            if a*x + b*y > c:
                break
            a, b, c = candidate
            if a*x + b*y > c:
                hit = candidate
                break
        else:
            for hit in scan:
                a, b, c = hit
                if a*x + b*y > c:
                    pool.observe(width - length_hint(scan, -1), hit)
                    break
            else:
                pool.observe()
                out.append(True)
                continue
        if rule is None:
            primary[source] = hit
        else:
            backup[source] = hit
        out.append(False)
    return tuple(out)


def _demands(caps, rows):
    width = len(caps)
    pool = _Shared(width)
    front = pool.front
    primary, backup = {}, {}
    get = primary.get
    active = True
    out = []
    for source, values in rows:
        if active:
            rule = get(source)
            if rule is not None:
                if values[rule] > caps[rule]:
                    out.append(False)
                    continue
                spare = backup.get(source)
                if spare is not None and values[spare] > caps[spare]:
                    primary[source], backup[source] = spare, rule
                    out.append(False)
                    continue
        hit = None
        scan = iter(values)
        limits = caps
        if active and front:
            limits = iter(caps)
            for i, j in enumerate(front):
                if next(scan) > next(limits):
                    hit = i
                    break
                if values[j] > caps[j]:
                    hit = j
                    break
        if hit is None:
            if all(map(le, scan, limits)):
                if active:
                    pool.observe()
                    if out and out[-1]:
                        active = False
                out.append(True)
                continue
            if not active:
                if out[-1]:
                    out.append(False)
                    continue
                active = True
                rule = get(source)
            # Failure is already established. An iterator length estimate
            # can suggest a column, but cannot authorize a future rejection.
            hit = width - 1 - length_hint(scan, -1)
            if not 0 <= hit < width:
                pool.observe()
                out.append(False)
                continue
            pool.observe(hit + 1, hit)
        if rule is None:
            primary[source] = hit
        elif rule != hit:
            backup[source] = hit
        out.append(False)
    return tuple(out)


def improved(payload):
    operation, rules, rows = payload
    if not rows:
        return ()
    if not rules:
        return (True,) * len(rows)
    if operation == "message":
        if len(rules) == 1:
            phrase = rules[0]
            return tuple(phrase not in text for _, text in rows)
        return _messages(rules, rows)
    if operation == "point":
        if len(rules) == 1:
            a, b, c = rules[0]
            return tuple(a*x + b*y <= c for _, (x, y) in rows)
        return _points(rules, rows)
    if operation == "demand":
        if len(rules) == 1:
            cap = rules[0]
            return tuple(values[0] <= cap for _, values in rows)
        return _demands(rules, rows)
    raise ValueError(operation)
