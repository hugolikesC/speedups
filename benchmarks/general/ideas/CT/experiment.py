"""Reuse results of pure integer comparison programs across nearby inputs."""

from collections import deque


class _Probe:
    __slots__ = ("x", "lo", "hi", "cuts")

    def __init__(self, x):
        self.x, self.lo, self.hi = x, float("-inf"), float("inf")
        self.cuts = 0

    def _cut(self, c, step=0):
        if type(c) is not int:
            raise TypeError("compare each parameter with an ordinary integer")
        self.cuts += 1
        c += step
        if self.x < c:
            self.hi = min(self.hi, c)
            return True
        self.lo = max(self.lo, c)
        return False

    def __lt__(self, c):
        return self._cut(c)

    def __ge__(self, c):
        return not self._cut(c)

    def __le__(self, c):
        return self._cut(c, 1)

    def __gt__(self, c):
        return not self._cut(c, 1)

    def __eq__(self, c):
        return not self._cut(c) and self._cut(c, 1)

    def __bool__(self):
        raise TypeError("use explicit comparisons")


class Reuse:
    """One region per fixed-arity comparison-only function. See idea.md."""

    def __init__(self, fn, join=True, pause=True):
        self.fn, self.join, self.pause = fn, join, pause
        self.box = self.answer = None
        self.streak = self.cool = 0
        self.hits = self.traces = self.skips = self.cuts = self.axes = 0
        self.equalities = self.faces = self.clips = self.joins = 0

    def _extend(self, box, point, k):
        # Span the two touching intervals along k. Intersect all other axes.
        self.faces += 1
        a, b = self.box[k]
        c, d = box[k]
        if b != c and d != a:
            return box
        grown = list(box)
        grown[k] = min(a, c), max(b, d)
        for i, (lo, hi) in enumerate(self.box):
            if i != k:
                self.clips += 1
                if not lo <= point[i] < hi:
                    return box
                grown[i] = max(lo, box[i][0]), min(hi, box[i][1])
        self.joins += 1
        return grown

    def __call__(self, *point):
        if self.cool:
            self.cool -= 1
            self.skips += 1
            return self.fn(*point)
        if self.box is not None:
            if len(point) != len(self.box):
                raise TypeError("expected fixed arity")
            for k, (lo, hi) in enumerate(self.box):
                self.axes += 1
                if not lo <= point[k] < hi:
                    break
            else:
                self.streak = 0
                self.hits += 1
                return self.answer
            if self.pause and self.streak == 3:
                # Fourth consecutive miss. Discard the proof before this call.
                self.box = self.answer = None
                self.streak, self.cool = 0, 16
                self.skips += 1
                return self.fn(*point)

        probes = tuple(_Probe(x) for x in point)
        value = self.fn(*probes)
        self.traces += 1
        self.cuts += sum(p.cuts for p in probes)
        box = [(p.lo, p.hi) for p in probes]
        if self.join and self.box is not None and type(value) is type(self.answer) is int:
            self.equalities += 1
            if value == self.answer:
                box = self._extend(box, point, k)
        self.box, self.answer = box, value
        self.streak += 1
        return value


# Direct implementations. Each tick counts one comparison with a parameter.
def hops(edges, ticks, limit):
    goal = len(edges) - 1
    seen = {0}
    todo = deque([(0, 0)])
    while todo:
        node, dist = todo.popleft()
        for dest, cost in edges[node]:
            if dest in seen:
                continue
            ticks[0] += 1
            if cost > limit:
                continue
            if dest == goal:
                return dist + 1
            seen.add(dest)
            todo.append((dest, dist + 1))
    return -1


def pages(widths, ticks, width, height):
    count, used, bottom = 1, -8, 16
    for word in widths:
        candidate = used + 8 + word
        ticks[0] += 1
        if candidate > width:
            used = word
            bottom += 16
            ticks[0] += 1
            if bottom > height:
                count += 1
                bottom = 16
        else:
            used = candidate
    return count


def transitions(samples, ticks, lower, upper):
    state = False
    changes = []
    for i, value in enumerate(samples):
        ticks[0] += 1
        if (value <= lower if state else value >= upper):
            state = not state
            changes.append(i)
    return tuple(changes)


def rank(keys, ticks, x):
    a, b = 0, len(keys)
    while a < b:
        mid = (a + b) // 2
        ticks[0] += 1
        if x < keys[mid]:
            b = mid
        else:
            a = mid + 1
    return a


def cases():
    edges = tuple(
        tuple((i + step, cost) for step, cost in (
            (1, 10), (4, 30 + 10 * ((7 * i + 2) % 11)),
            (9, 60 + 10 * ((5 * i + 3) % 11)),
        ) if i + step < 160)
        for i in range(160)
    )
    jitter = [(x,) for t in range(40, 161, 10) for i in range(5)
              for x in (t - i - 1, t + i)]
    yield "hops", hops, edges, jitter
    words = tuple(8 * (1 + (i * i + 5 * i + 2) % 13) for i in range(240))
    resize = [(x, 3 * x // 4) for x in range(240, 720)]
    yield "pages", pages, words, resize + resize[::-1]
    samples = tuple(50 * ((i // 6) % 4) + (i * 7 % 11) for i in range(384))
    for name, radius in (("transitions", 30), ("dense", 10)):
        sliders = [(l, u) for l in range(40, 60)
                   for u in range(105 - radius, 105 + radius)]
        yield name, transitions, samples, sliders
    keys = tuple(range(256))
    yield "rank", rank, keys, [(i * 73 % 256,) for i in range(256)]
    yield "toggle", rank, keys, [(7,), (191,)] * 128


def run(name, fn, data, points):
    ticks = [0]

    def direct(*point):
        return fn(data, ticks, *point)

    expected = [direct(*p) for p in points]
    print(name, "requests", len(points), "outputs", len(set(expected)),
          "direct comparisons", ticks[0])
    ticks[0] = 0
    exact, answers, missing = {}, [], object()
    for p in points:
        value = exact.get(p, missing)
        if value is missing:
            value = exact[p] = direct(*p)
        answers.append(value)
    assert answers == expected
    print(" exact", "calls/keys", len(exact), "comparisons", ticks[0])
    for label, join, pause in (("single", False, True), ("always", True, False),
                               ("joined", True, True)):
        ticks[0] = 0
        engine = Reuse(direct, join, pause)
        answers = [engine(*p) for p in points]
        assert answers == expected
        assert engine.hits + engine.traces + engine.skips == len(points)
        print(" " + label, "comparisons", ticks[0],
              "hits", engine.hits, "traces", engine.traces,
              "bypassed", engine.skips, "cuts", engine.cuts,
              "axes", engine.axes, "equalities", engine.equalities,
              "faces", engine.faces, "clips", engine.clips, "joins", engine.joins)


def main():
    for case in cases():
        run(*case)


if __name__ == "__main__":
    main()
