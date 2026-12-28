"""Reuse unchanged segments across short queues of edits and ordered reads."""


def direct(data, requests, scan, empty):
    """One ordinary range reduction after each edit."""
    for a, b, patch, lo, hi in requests:
        if a != b or patch:
            data[a:b] = patch
        yield scan(data, lo, hi) if lo != hi else empty


def _pair(first, second):
    # Coordinates of the two possible overlaps in the FIRST read.
    x, y = first[3:]
    a, b, patch, u, v = second
    shift = len(patch) - (b - a)
    if a == b and not patch:
        a = b = 0
    parts = []
    for start, end, delta in ((max(x, u), min(y, v, a), 0),
                              (max(x, u - shift, b), min(y, v - shift), shift)):
        if start >= end:
            continue
        if x < start:
            parts.append((start - x, 1))
        if u < start + delta:
            parts.append((start + delta - u, 2))
        parts.append((end - start, 3))
        x, u = end, end + delta
    if x < y:
        parts.append((y - x, 1))
    if u < v:
        parts.append((v - u, 2))
    return parts


def _cut(pieces, offset):
    """Split at a current offset. Negative widths belong to past versions."""
    if not offset:
        return 0
    for index, (size, mask) in enumerate(pieces):
        if size > 0:
            if offset <= size:
                if offset < size:
                    pieces[index] = offset, mask
                    pieces.insert(index + 1, (size - offset, mask))
                return index + 1
            offset -= size
    raise ValueError("offset exceeds current length")


def _many(length, requests, pieces):
    # Each bit identifies a consumer. A split preserves ALL prior demands.
    if length:
        pieces.append((length, 0))
    bit = 1
    for a, b, patch, lo, hi in requests:
        if a != b or patch:
            left = _cut(pieces, a)
            if a != b:
                for i in range(left, _cut(pieces, b)):
                    size, mask = pieces[i]
                    if size > 0:
                        pieces[i] = -size, mask
            if patch:
                pieces.insert(left, (len(patch), 0))
        if lo != hi:
            left = _cut(pieces, lo)
            for i in range(left, _cut(pieces, hi)):
                size, mask = pieces[i]
                if size > 0:
                    pieces[i] = size, mask | bit
        bit <<= 1
    parts = []
    for size, mask in pieces:
        if mask:
            if parts and parts[-1][1] == mask:
                parts[-1] = parts[-1][0] + abs(size), mask
            else:
                parts.append((abs(size), mask))
    return parts


def _choose(length, requests, grain, audit=None):
    count = len(requests)
    if not 2 <= count <= 8 or grain is None:
        return None
    # Previously read occurrences that survived all edits end at or before
    # 'right'. Reads beyond it and complete overwrites need no partition.
    total = longest = right = possible = 0
    for a, b, patch, lo, hi in requests:
        if right > a and (a != b or patch):
            right = a if right <= b else right + len(patch) - (b - a)
        size = hi - lo
        total += size
        if size > longest:
            longest = size
        if lo < right:
            possible += min(hi, right) - lo
        if size and hi > right:
            right = hi
    possible = min(possible, total - longest)
    if possible < count * grain or 8 * possible <= total:
        return None
    if count == 2:
        parts = _pair(*requests)
    else:
        parts = _many(length, requests, [] if audit is None else audit)
    saved, uses = total, 0
    for size, mask in parts:
        saved -= size
        uses += mask.bit_count()
    if audit is not None:
        audit.candidate = parts
    if saved < grain * max(count, uses) or 8 * saved <= total:
        return None
    return parts


def _replay(data, requests, scan, join, empty, parts, done=None, audit=None):
    # A previous consumer might have stopped early, even on a shared part.
    missing = object()
    cached = [missing] * len(parts)
    bit = 1
    for a, b, patch, lo, hi in requests:
        if a != b or patch:
            data[a:b] = patch
        pos, answer = lo, empty
        if lo != hi:
            for i, (size, mask) in enumerate(parts):
                if mask & bit:
                    piece = cached[i]
                    if piece is missing:
                        piece = scan(data, pos, pos + size)
                        if mask >= bit * 2:
                            cached[i] = piece
                    answer = piece if pos == lo else join(answer, piece)
                    pos += size
                    if done is not None and pos < hi and done(answer):
                        break
            if audit is not None:
                audit.tests += i + 1
        bit <<= 1
        yield answer
    if audit is not None:
        audit.stores = sum(x is not missing for x in cached)


def coalesce(data, requests, scan, join, empty, *, grain=32, done=None):
    """Yield a summary after each (a, b, patch, lo, hi) splice and read.

    On each next(), data[a:b] = patch precedes a read over data[lo:hi].
    Keep the queue fixed and leave mutation to the iterator. Scan must return
    immutable, position-independent summaries with an associative join.
    If supplied, done(x) must imply join(x, y) == x for every continuation y.
    Use grain=None to bypass planning or set a minimum reuse in item units.
    """
    parts = _choose(len(data), requests, grain)
    if parts is None:
        return direct(data, requests, scan, empty)
    return _replay(data, requests, scan, join, empty, parts, done)


# Three complete reductions. All reads below use one indexed visit per item.
def _bill(rows, lo, hi):
    total = 0
    for i in range(lo, hi):
        count, cents, discount, tax = rows[i]
        net = (count * cents * (10000 - discount) + 5000) // 10000
        total += net + (net * tax + 5000) // 10000
    return total


def _outage(rows, lo, hi):
    head = tail = best = 0
    for i in range(lo, hi):
        if rows[i]:
            tail += 1
            if tail == i - lo + 1:
                head = tail
            if tail > best:
                best = tail
        else:
            tail = 0
    return hi - lo, head, tail, best


def _combine_runs(x, y):
    a, p, r, u = x
    b, q, s, v = y
    return (a + b, a + q if p == a else p, b + r if s == b else s,
            max(u, v, r + q))


def _route(rows, lo, hi):
    first = last = rows[lo]
    gain = 0
    for i in range(lo + 1, hi):
        here = rows[i]
        if here > last:
            gain += here - last
        last = here
    return first, last, gain


def _link(x, y):
    return x[0], y[1], x[2] + y[2] + max(0, y[0] - x[1])


def _any(rows, lo, hi):
    for i in range(lo, hi):
        if rows[i]:
            return True
    return False


def _adjust_bill(rows, requests):
    # Stronger control for full invoices only. Subtract the removed subtotal.
    for i, (a, b, patch, lo, hi) in enumerate(requests):
        if i and a < b:
            total -= _bill(rows, a, b)
        if a != b or patch:
            rows[a:b] = patch
        assert (lo, hi) == (0, len(rows))
        if not i:
            total = _bill(rows, lo, hi)
        elif patch:
            total += _bill(rows, a, a + len(patch))
        yield total


class _Rows(list):
    visits = edits = removed = added = shifted = 0

    def __getitem__(self, index):
        self.visits += 1
        return super().__getitem__(index)

    def __setitem__(self, span, patch):
        width = span.stop - span.start
        self.edits += 1
        self.removed += width
        self.added += len(patch)
        if width != len(patch):
            self.shifted += len(self) - span.stop
        super().__setitem__(span, patch)


class _Audit(list):
    # Instrument the planner's ordinary scratch list in the demonstration.
    probes = rewrites = shifts = tests = stores = 0
    candidate = ()

    def __iter__(self):
        for row in super().__iter__():
            self.probes += 1
            yield row

    def __getitem__(self, i):
        self.probes += 1
        return super().__getitem__(i)

    def __setitem__(self, i, item):
        self.rewrites += 1
        super().__setitem__(i, item)

    def insert(self, i, item):
        self.shifts += len(self) - i
        super().insert(i, item)


def _example(name, initial, requests, scan, join, empty, grain=32, done=None):
    left, right, audit = _Rows(initial), _Rows(initial), _Audit()
    scans = joins = checks = 0

    def read(data, lo, hi):
        nonlocal scans
        scans += 1
        return scan(data, lo, hi)

    def merge(x, y):
        nonlocal joins
        joins += 1
        return join(x, y)

    def terminal(x):
        nonlocal checks
        checks += 1
        return done(x)

    stop = None if done is None else terminal
    baseline = direct(left, requests, scan, empty)
    parts = _choose(len(right), requests, grain, audit)
    trial = (direct(right, requests, read, empty) if parts is None else
             _replay(right, requests, read, merge, empty, parts, stop, audit))
    if scan is _bill:
        extra = _Rows(initial)
        adjusted = _adjust_bill(extra, requests)

    answers = []
    for _ in requests:
        expect, actual = next(baseline), next(trial)
        assert expect == actual and type(expect) is type(actual) and left == right
        if scan is _bill:
            alternative = next(adjusted)
            assert alternative == actual and extra == right
        answers.append(actual)
    if list(trial) or list(baseline) or (scan is _bill and list(adjusted)):
        raise AssertionError("surplus reply")
    for field in ("edits", "removed", "added", "shifted"):
        assert getattr(left, field) == getattr(right, field)

    q = len(requests)
    full = sum(hi - lo for _, _, _, lo, hi in requests)
    nonempty = sum(lo != hi for _, _, _, lo, hi in requests)
    slots = len(parts or ())
    hits = joins + nonempty - scans
    if done is None:
        assert audit.stores == sum(mask.bit_count() > 1 for _, mask in parts or ())
        assert hits == sum(mask.bit_count() - 1 for _, mask in parts or ())
        assert scans == (slots if parts else nonempty)
        assert audit.tests == slots * nonempty
    if scan is not _any:
        assert left.visits == full
        assert right.visits == (sum(w for w, _ in parts) if parts else full)
    decision = "reuse" if parts else "late-direct" if audit.candidate else "direct"
    headers = q if 2 <= q <= 8 and grain is not None else 0
    print(f"{name}  q={q} {decision}  answers={answers}")
    print(f"  visits={left.visits}->{right.visits}/{full}  scans={nonempty}->{scans}"
          f"  joins={joins}  tests={audit.tests}  checks={checks}"
          f"  cache={slots}/{audit.stores}/{hits}")
    print(f"  plan={headers}/{len(audit)}/{audit.probes}/{audit.rewrites}/"
          f"{audit.shifts}/{len(audit.candidate)}  edits={right.edits}/"
          f"{right.removed}/{right.added}/{right.shifted}")
    if scan is _bill:
        print(f"  additive control visits={extra.visits}/{full}")


def main():
    from operator import add, or_

    if not __debug__:
        raise SystemExit("Run the demonstration with assertions enabled.")
    bill = [(1 + i % 6, 89 + 43 * i % 2400, 125 * (i % 5), 750 * (i % 2))
            for i in range(4096)]
    _example("invoice", bill, [
        (0, 0, (), 0, 4096), (3072, 3074, ((4, 137, 250, 750),), 0, 4095),
        (57, 57, ((5, 970, 0, 750), (2, 319, 500, 0)), 0, 4097),
        (2032, 2033, (), 0, 4096)], _bill, add, 0)

    samples = [i % 127 < 5 for i in range(4096)]
    samples[1920:1930] = [True] * 4 + [False] + [True] * 5
    _example("outages", samples, [
        (0, 0, (), 512, 3584), (1924, 1925, (True,), 256, 3584),
        (1922, 1927, (), 0, 3072), (1922, 1922, (True,) * 3, 1024, 4094),
        (0, 0, (), 0, 1100)], _outage, _combine_runs, (0, 0, 0, 0))

    route = [200 + (i * 7 % 119) // 3 + i // 80 for i in range(4096)]
    _example("trail", route, [(0, 0, (), 0, 3500),
             (1743, 1752, (242, 256, 249), 400, 4090)], _route, _link, None)
    groups = [(0, 0, (), i, i + 1024) for i in (0, 1024, 2048, 3072)]
    for label, jobs in (
        ("single", groups[:1]), ("tiny", [(0, 0, (), 0, 8)] * 2),
        ("disjoint", groups), ("reverse", groups[::-1]),
        ("overwrite", [(0, 4096, (v,) * 4096, 0, 4096) for v in (0, 1, 2)]),
    ):
        _example(label, route, jobs, _route, _link, None)

    flags = [False] * 6144
    windows = [(0, 0, (), 0, 4096), (0, 0, (), 64, 6144)]
    _example("no hits", flags, windows, _any, or_, False)
    flags[0] = flags[64] = True
    _example("early hits", flags, windows, _any, or_, False)
    _example("absorbing", flags, windows, _any, or_, False, done=bool)
    _example("opt out", flags, windows, _any, or_, False, grain=None)


if __name__ == "__main__":
    main()
