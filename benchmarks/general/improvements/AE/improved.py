"""Screen changing rows and certify regions of queries on reused constraints."""

from math import isqrt
from operator import length_hint


class _Layout:
    __slots__ = ("hot", "pairs", "span", "cold", "credit", "table", "region",
                 "width", "compact")

    def __init__(self):
        self.hot = self.compact = ()
        self.width = -1
        self.pairs = {}
        self.span = 0
        self.credit = 16
        self.cold = None
        self.table = self.region = None

    def learn(self, n, remaining):
        tail = -1 - length_hint(remaining)
        head = n + tail
        if head < 0:
            return
        if self.credit <= 0:
            previous = self.cold
            if previous is None or (previous[0] != head and previous[1] != tail):
                self.cold = head, tail
                return
            self.credit = 16
            self.cold = None
        if head in self.hot or tail in self.hot:
            return
        if len(self.hot) - len(self.pairs) // 2 >= 8:
            self.hot = ()
            self.pairs.clear()
            self.span = 0
        ends = (head, tail) if head < -tail else (tail, head)
        # Pairs learned at one width alias exactly there. A change in
        # training width retires the compact plan until a fresh start.
        if not self.hot:
            self.width = n
            self.compact = (ends[0],)
        elif self.width == n:
            self.compact += (ends[0],)
        else:
            self.width = -1
        self.hot += ends
        self.pairs[head] = tail
        self.pairs[tail] = head
        self.span = max(self.span, head + 1, -tail)

    def charge(self, count):
        # Count wasted probes on passing scans. A cold layout can wake up
        # when consecutive failed scans rediscover a common position.
        self.credit -= count
        if self.credit <= 0:
            self.hot = self.compact = ()
            self.pairs.clear()
            self.span = 0

    def resolve(self, hit, n):
        other = self.pairs.get(hit)
        if other is not None and abs(hit - other) != n:
            self.hot = tuple(i for i in self.hot if i != other)
            del self.pairs[hit], self.pairs[other]
            self.width = -1
            # The old span remains a safe upper bound.


def _new(models, group):
    if len(models) == 32:
        models.clear()
    model = models[group] = _Layout()
    return model


def _capacity(parts):
    # An empty tuple denotes unlimited capacity. False disables certification.
    bound = None
    for part in parts:
        stock, held, units = part
        if (type(part) is not tuple or type(stock) is not int
                or type(held) is not int or type(units) is not int or units < 0):
            return False
        if units:
            if bound is None or held + bound * units > stock:
                bound = (stock - held) // units
        elif held > stock:
            return (-1,)
    return () if bound is None else (bound,)


def _free_gap(start, end, bookings, model):
    # None means this specific query failed. No reusable result was built.
    lo = hi = None
    stream = iter(bookings)
    for item in stream:
        left, right = item
        if type(item) is not tuple or type(left) is not int or type(right) is not int:
            return False
        if right <= start:
            if lo is None or lo < right:
                lo = right
        elif left >= end:
            if hi is None or left < hi:
                hi = left
        else:
            model.learn(len(bookings), stream)
            return None
    return lo, hi


def _clearance(x, y, radius, pins, model):
    clearance = None
    stream = iter(pins)
    for pin in stream:
        a, b, size = pin
        if (type(pin) is not tuple or type(a) is not int
                or type(b) is not int or type(size) is not int or size < 0):
            return False
        dx, dy = a - x, b - y
        distance2 = dx * dx + dy * dy
        if clearance is not None:
            gap = clearance + size
            if distance2 >= gap * gap:
                continue
        clearance = isqrt(distance2) - size
        if clearance < radius:
            model.learn(len(pins), stream)
            return None
    return x, y, clearance


def _stock(rows):
    answers = []
    models = {}
    for group, quantity, parts in rows:
        m = models.get(group)
        if m is None:
            m = _new(models, group)
        if (m.table is parts and m.region is not False and type(parts) is tuple
                and type(quantity) is int and quantity >= 0):
            if m.region is None:
                m.region = _capacity(parts)
            limit = m.region
            if limit is not False:
                answers.append(not limit or quantity <= limit[0])
                continue
        n = len(parts)
        probes = m.compact if n == m.width else m.hot
        if n < m.span:
            probes = [i for i in probes if -n <= i < n]
        for i in probes:
            stock, held, units = parts[i]
            if held + quantity * units > stock:
                if m.pairs and n != m.width:
                    m.resolve(i, n)
                m.credit = 16
                answers.append(False)
                break
        else:
            stream = iter(parts)
            for stock, held, units in stream:
                if held + quantity * units > stock:
                    m.learn(n, stream)
                    answers.append(False)
                    break
            else:
                if probes:
                    m.charge(len(probes))
                if m.table is not parts:
                    m.table = parts
                    m.region = None
                answers.append(True)
    return tuple(answers)


def _meeting(rows):
    answers = []
    models = {}
    for group, (start, end), bookings in rows:
        m = models.get(group)
        if m is None:
            m = _new(models, group)
        build = (m.table is bookings and m.region is not False
                 and type(bookings) is tuple and type(start) is int and type(end) is int)
        if build and m.region is not None:
            lo, hi = m.region
            if (lo is None or lo <= start) and (hi is None or end <= hi):
                answers.append(True)
                continue
        n = len(bookings)
        probes = m.compact if n == m.width else m.hot
        if n < m.span:
            probes = [i for i in probes if -n <= i < n]
        for i in probes:
            left, right = bookings[i]
            if left < end and start < right:
                if m.pairs and n != m.width:
                    m.resolve(i, n)
                m.credit = 16
                answers.append(False)
                break
        else:
            if build:
                region = _free_gap(start, end, bookings, m)
                if region is not False:
                    if region is not None:
                        m.region = region
                    answers.append(region is not None)
                    continue
                m.region = False
            stream = iter(bookings)
            for left, right in stream:
                if left < end and start < right:
                    m.learn(n, stream)
                    answers.append(False)
                    break
            else:
                if probes:
                    m.charge(len(probes))
                if m.table is not bookings:
                    m.table = bookings
                    m.region = None
                answers.append(True)
    return tuple(answers)


def _fixture(rows):
    answers = []
    models = {}
    for group, (x, y, radius), pins in rows:
        m = models.get(group)
        if m is None:
            m = _new(models, group)
        build = (m.table is pins and m.region is not False and type(pins) is tuple
                 and type(x) is int and type(y) is int
                 and type(radius) is int and radius >= 0)
        if build and m.region is not None:
            u, v, room = m.region
            if room is None:
                answers.append(True)
                continue
            dx, dy, slack = x - u, y - v, room - radius
            if slack >= 0 and dx * dx + dy * dy <= slack * slack:
                answers.append(True)
                continue
        n = len(pins)
        probes = m.compact if n == m.width else m.hot
        if n < m.span:
            probes = [i for i in probes if -n <= i < n]
        for i in probes:
            a, b, size = pins[i]
            dx, dy, gap = a - x, b - y, radius + size
            if dx * dx + dy * dy < gap * gap:
                if m.pairs and n != m.width:
                    m.resolve(i, n)
                m.credit = 16
                answers.append(False)
                break
        else:
            if build:
                region = _clearance(x, y, radius, pins, m)
                if region is not False:
                    if region is not None:
                        m.region = region
                    answers.append(region is not None)
                    continue
                m.region = False
            stream = iter(pins)
            for a, b, size in stream:
                dx, gap = a - x, radius + size
                # This squared threshold is exact even after conversion to
                # binary64. Otherwise keep the original arithmetic.
                if type(gap) is int and gap <= (1 << 26) and abs(dx) >= gap:
                    continue
                dy = b - y
                if dx * dx + dy * dy < gap * gap:
                    m.learn(n, stream)
                    answers.append(False)
                    break
            else:
                if probes:
                    m.charge(len(probes))
                if m.table is not pins:
                    m.table = pins
                    m.region = None
                answers.append(True)
    return tuple(answers)


def improved(payload):
    kind, rows = payload
    if kind == "stock":
        return _stock(rows)
    if kind == "meeting":
        return _meeting(rows)
    return _fixture(rows)
