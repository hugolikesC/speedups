"""Stable minimum by demand, with a bounded budget for failed exclusions."""

from random import Random


def _scan(start, stop, best, score):
    for i in range(start, stop):
        candidate = score(i), i
        if candidate < best:
            best = candidate
    return best


def direct(n, score, lower):
    if n:
        return _scan(1, n, (score(0), 0), score)
    return None


class Minimum:
    """Return (minimum integer score, first index), or None for no choices."""

    def __init__(self, *, hint=True, throttle=True):
        self.hint = hint
        self.throttle = throttle
        self.last = 0
        self.balance = 8
        self.runs = 0  # Telemetry for the most recent call only.

    def __call__(self, n, score, lower):
        self.runs = 0
        if not n:
            return None
        seed = self.last if self.last < n else 0
        best = score(seed), seed
        for i, stop in ((0, seed), (seed + 1, n)):
            while i < stop:
                if self.balance < 0:
                    # Spend the cooldown in a plain scan, even across requests.
                    end = min(stop, i - self.balance)
                    self.balance += end - i
                    self.runs += 1
                    best = _scan(i, end, best, score)
                    i = end
                    continue
                if (lower(i), i) >= best:
                    if self.throttle:
                        self.balance = min(8, self.balance + 1)
                else:
                    if self.throttle:
                        self.balance = self.balance - 1 if self.balance else -15
                    candidate = score(i), i
                    if candidate < best:
                        best = candidate
                i += 1
        if self.hint:
            self.last = best[1]
        return best


# Each synthetic inventory returns a request builder. The full callback also
# reports the exact number of inner steps, stripped by measure before selection.
N = 32


def patches(rng, target):
    images = [bytes([rng.randrange(256) if target is not None else 0]) + rng.randbytes(31)
              for _ in range(N)]

    def request(turn):
        if target is None:
            query = b"\x00" + rng.randbytes(31)
        else:
            q = bytearray(images[target])
            q[1 + turn % 31] ^= 7
            query = bytes(q)

        def full(i):
            return sum((a - b) ** 2 for a, b in zip(query, images[i])), len(query)

        return full, lambda i: (query[0] - images[i][0]) ** 2
    return request


def _distance(x, y):
    row = list(range(len(y) + 1))
    for j, a in enumerate(x, 1):
        previous, row = row, [j]
        for k, b in enumerate(y, 1):
            row.append(min(row[-1] + 1, previous[k] + 1, previous[k - 1] + (a != b)))
    return row[-1]


def labels(rng, target):
    words = []
    for i in range(N):
        size = 12 if target is None or i == target else rng.randrange(8, 17)
        words.append(bytes(rng.randrange(8) for _ in range(size)))

    def request(turn):
        if target is None:
            query = bytes([9] + [rng.randrange(8) for _ in range(11)])
        else:
            q = bytearray(words[target])
            q[turn % 12] ^= 1
            query = bytes(q)

        def full(i):
            word = words[i]
            return _distance(word, query), (len(word) + 1) * (len(query) + 1)

        return full, lambda i: abs(len(words[i]) - len(query))
    return request


def pipelines(rng, target):
    ready = [rng.randrange(16) if target is None or i == target
             else rng.randrange(40, 160) for i in range(N)]
    releases = [[rng.randrange(24 if target is not None else 96) for _ in range(32)]
                for _ in range(N)]

    def request(turn):
        duration = [rng.randrange(1, 4) for _ in range(32)]

        def full(i):
            t = ready[i]
            for release, cost in zip(releases[i], duration):
                t = max(t, release) + cost
            return t, len(duration)

        return full, ready.__getitem__
    return request


def measure(selector, jobs):
    calls = probes = steps = runs = 0
    answers = []
    for full, floor in jobs:
        def score(i):
            nonlocal calls, steps
            calls += 1
            value, units = full(i)
            steps += units
            return value

        def lower(i):
            nonlocal probes
            probes += 1
            return floor(i)

        answers.append(selector(N, score, lower))
        if isinstance(selector, Minimum):
            runs += selector.runs
    return answers, (calls, steps, probes, runs)


def demo():
    print("application phase method scores inner_steps probes cooldown_runs")
    for build in (patches, labels, pipelines):
        rng = Random(1)
        methods = (("direct", direct), ("ordered", Minimum(hint=False, throttle=False)),
                   ("hinted", Minimum(throttle=False)), ("bounded", Minimum()))
        for phase, target in (("near", 29), ("unrelated", None), ("return", 27)):
            if target is None:
                jobs = [build(rng, None)(t) for t in range(12)]
            else:
                request = build(rng, target)
                jobs = [request(t) for t in range(12)]
            for name, selector in methods:
                answers, metrics = measure(selector, jobs)
                if name == "direct":
                    reference = answers
                else:
                    assert answers == reference
                calls, steps, probes, runs = metrics
                if name == "bounded":
                    eligible = len(jobs) * (N - 1)
                    saved = N * len(jobs) - calls
                    assert 16 * probes <= 30 * saved + eligible + 135
                print(build.__name__, phase, name, *metrics)


if __name__ == "__main__":
    demo()
