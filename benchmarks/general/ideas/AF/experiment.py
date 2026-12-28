"""Two exact decision regions for an ordered stream of changing requests."""


class _Axis:
    __slots__ = ("value", "lo", "hi", "tests")

    def __init__(self, value):
        self.value = value
        self.lo, self.hi = 0, 1 << 32
        self.tests = 0

    def __lt__(self, cut):
        self.tests += 1
        if self.value < cut:
            self.hi = min(self.hi, cut)
            return True
        self.lo = max(self.lo, cut)
        return False

    def __bool__(self):
        raise TypeError("Use only axis < integer comparisons")

    def __eq__(self, other):
        raise TypeError("Use only axis < integer comparisons")


def _trace(program, x, y):
    a, b = _Axis(x), _Axis(y)
    code = program(a, b)
    return (a.lo, a.hi, b.lo, b.hi, code), a.tests + b.tests


def _join(old, new, x, y):
    """Cross a shared edge, keeping only the common transverse span."""
    l, r, b, t, code = old
    u, v, s, w, other = new
    if code != other:
        return None
    # A shared transverse endpoint preserves at least one whole region.
    if (r == u or v == l) and (b == s or t == w) and b <= y < t:
        return min(l, u), max(r, v), max(b, s), min(t, w), code
    if (t == s or w == b) and (l == u or r == v) and l <= x < r:
        return max(l, u), min(r, v), min(b, s), max(t, w), code
    return None


class Regions:
    """For pure threshold programs under the contract in idea.md."""

    def __init__(self, program, fuse=True, keep_active=False):
        self.program = program
        self.fuse = fuse
        self.keep_active = keep_active
        self.boxes = []
        self.streak = self.cool = 0
        self.probes = self.hits = self.skips = self.traces = 0
        self.tests = self.attempts = self.joins = self.moves = 0
        self.drops = 0

    def __call__(self, x, y):
        if self.cool:
            self.cool -= 1
            self.skips += 1
            return self.program(x, y)

        boxes = self.boxes
        for i, (l, r, b, t, code) in enumerate(boxes):
            self.probes += 1
            if l <= x < r and b <= y < t:
                self.hits += 1
                self.streak = 0
                if i:
                    boxes.reverse()
                    self.moves += 1
                return code

        box, tests = _trace(self.program, x, y)
        self.traces += 1
        self.tests += tests
        self.streak += 1
        if self.streak == 8:
            self.streak, self.cool = 0, 32

        # Preserve broad inactive regions across one-off active requests.
        if box[4] and not self.keep_active:
            self.drops += 1
            return box[4]
        if self.fuse:
            for i, old in enumerate(boxes):
                self.attempts += 1
                joined = _join(old, box, x, y)
                if joined is not None:
                    self.joins += 1
                    boxes[i] = joined
                    if i:
                        boxes.reverse()
                        self.moves += 1
                    return box[4]
        if len(boxes) == 2:
            boxes.pop()
        boxes.insert(0, box)
        return box[4]


def canvas():
    # First selectable item in paint priority order.
    items = tuple((16*i, 16*i+16, 200+i%23, 260+i%11) if i < 32 else
                  (16*i, 16*i+16, 30+i%13, 95+i%11) for i in range(64))

    def pick(x, y):
        for i, (l, r, b, t) in enumerate(items):
            if not x < l and x < r and not y < b and y < t:
                return i + 1
        return 0

    return pick


def paragraph():
    # Fixed font advances. A positive result requests an overflow control.
    words = tuple(12 + (37*i + i*i) % 77 for i in range(56))

    def overflow(width, height):
        lines, used = 1, 0
        for word in words:
            needed = used + 4 + word if used else word
            if width < needed:
                if width < word:
                    return 1
                lines += 1
                used = word
            else:
                used = needed
        return int(height < 18 * lines)

    return overflow


def freight():
    # Directed aisle graph. Edges have exclusive width and height limits.
    graph = []
    for i in range(64):
        arcs = []
        for jump in (1, 3, 5):
            if i + jump > 64:
                continue
            width = 1500 if jump == 1 else 128 + (53*i + 73*jump) % 1024
            height = 1200 if jump == 1 else 600 + (17*i + 11*jump) % 100
            if i < 35 <= i + jump:
                if jump == 1:
                    height = 240
                else:
                    width, height = 640, 610 + 10*(i % 5)
            arcs.append((i + jump, width, height))
        graph.append(tuple(arcs))
    graph = tuple(graph)

    def reachable(width, height):
        seen = {0}
        for i, arcs in enumerate(graph):
            if i in seen:
                for dest, w, h in arcs:
                    if width < w and height < h:
                        seen.add(dest)
        return int(64 in seen)

    return reachable


def bands(x, y):
    if x < 1:
        return 1
    if x < 2:
        return 2
    return 3 if x < 3 else 0


def stream(kind, shuffle=False):
    for lap in (0, 1):
        for j in range(1024):
            p = (733*j) % 1024 if shuffle or lap else j
            ident = (29*p + 53*lap) % 1024
            rare = p % 128 == 63
            offset = (17*p) % 80 + 80*lap
            if kind == "canvas":
                x = p
                if p < 512:
                    y = 230+lap if rare else offset
                else:
                    y = 60+lap if rare else 130+offset
            elif kind == "bands":
                x, y = p % 4, p + 1024*lap
            elif kind == "paragraph":
                x = 128+p
                if p < 512:
                    y = 90+lap if rare else 700+offset
                else:
                    y = 32+lap if rare else 130+offset
            else:
                x = 128+p
                if p < 512:
                    y = 350+lap if rare else 700+offset
                else:
                    y = 200+lap if rare else 280+offset
            yield ident, x, y


def compare(label, program, rows, fuse=True, keep_active=False):
    engine = Regions(program, fuse, keep_active)
    n = active = direct_tests = skipped_tests = 0
    for ident, x, y in rows:
        # Plain baseline. A separate diagnostic replay counts its thresholds.
        expected = program(x, y)
        audit, tests = _trace(program, x, y)
        assert audit[4] == expected
        direct_tests += tests
        if engine.cool:
            skipped_tests += tests
        actual = engine(x, y)
        # Compare every ordered output, including inactive requests.
        assert (ident, actual) == (ident, expected), (label, n, x, y)
        assert len(engine.boxes) <= 2
        active += bool(actual)
        n += 1
    assert n == engine.hits + engine.traces + engine.skips
    upper = (2*engine.tests + skipped_tests + 4*engine.probes
             + 13*engine.attempts + 4*engine.joins)
    print(label, n, active, direct_tests, engine.hits, engine.traces,
          engine.skips, engine.tests, skipped_tests, engine.probes,
          engine.attempts, engine.joins, engine.moves, engine.drops, upper)


def main():
    print("case rows active direct_tests hits traces bypass trace_tests",
          "bypass_tests probes join_attempts joins promotions dropped cmp_bound")
    for name, make in (("canvas", canvas), ("paragraph", paragraph),
                       ("freight", freight), ("bands", lambda: bands)):
        program = make()
        compare(name, program, stream(name))
        if name != "bands":
            compare(name + "-separate", program, stream(name), False)
            compare(name + "-all", program, stream(name), keep_active=True)
            compare(name + "-shuffled", program, stream(name, True))
    compare("one-test", lambda x, y: int(y < 100), stream("paragraph"))


if __name__ == "__main__":
    main()
