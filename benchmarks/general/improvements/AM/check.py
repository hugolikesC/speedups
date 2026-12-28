"""Compare the two reviewed inputs and the local implementation."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from improved import improved


def load(name, path):
    # Only load the reviewed trial and competitor sources.
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def edges():
    for kind in ("sum", "recent", "walk"):
        yield f"no-{kind}", (kind, (), ())

    big = 1 << 250
    data = ((), (big, -big, big + 3, 0, -7, big), (0,))
    intervals = tuple((key, a, b) for key, row in enumerate(data)
                      for a in range(len(row) + 1)
                      for b in range(a, len(row) + 1))
    suffixes = tuple((key, a, code) for key, row in enumerate(data)
                     for a in range(len(row) + 1)
                     for code in (big, big + 3, big + 4, -big, -7, 0))
    yield "endpoints", ("sum", data, intervals * 2)
    yield "duplicates", ("recent", data, suffixes * 2)

    many = tuple((i, 0, -i, i) for i in range(301))
    keys = (300, 0, 147, 1, 300, 147, 0, 300)
    yield "sparse-sums", ("sum", many, tuple((k, 0, 4) for k in keys))
    yield "sparse-codes", ("recent", many, tuple((k, 1, k) for k in keys))
    yield "sparse-walks", ("walk", ((1, 0),) * 301,
                           tuple((k, 1, 255) for k in keys))

    # Exact growth thresholds, windows near either edge, and a jump to
    # the opposite end of the version after each local build.
    n = 4097
    series = tuple((i * 17) % 347 - 135 for i in range(n))
    spans = [(0, 128), (0, 256), (n - 128, n), (n - 256, n),
             (0, 256), (0, 257), (n - 512, n), (n - 130, n),
             (2049, 2561), (2048, 2049), (2048, 3072), (0, n)]
    yield "window-growth", ("sum", (series,),
                            tuple((0, l, r) for l, r in spans) * 2)
    probes = tuple((0, n - w, code)
                   for w in (128, 256, 257, 514, 513, 1024, 1025, n)
                   for code in (big, -big, series[n - w], series[-1], 0))
    yield "suffix-growth", ("recent", (series,), probes * 2)
    yield "early-hits", ("recent", (series,), tuple(
        (0, i, series[i]) for i in range(512)))

    # Each cycle crosses the dense admission threshold before testing
    # every exponent, including both byte and wide integer representations.
    for n in (1, 2, 15, 255, 256, 257, 521):
        cycle = tuple((i + 1) % n for i in range(n))
        sink = tuple(min(n - 1, i + 1) for i in range(n))
        star = (n - 1,) * n
        setup = tuple((key, i % n, 255) for key in range(3)
                      for i in range(1 + 30 * n // 255 + 3))
        probes = tuple((key, (53 * t + 2) % n, t) for t in range(256)
                       for key in range(3))
        yield f"powers-{n}", ("walk", (cycle, sink, star), setup + probes)

    n = 8192
    series = tuple(range(n))
    yield "cluster", ("sum", (series,), tuple(
        (0, a, a + 256) for a in (2816 + (37 * i % 129) for i in range(64))))
    yield "tail", ("recent", (series,), tuple(
        (0, n - 256, -1 - i) for i in range(64)))
    ring = tuple((i + 1) % n for i in range(n))
    yield "three-origins", ("walk", (ring,), tuple(
        (0, i % 3, 128 + i) for i in range(128)))
    starts = (0, 700, n - 1)
    yield "path-rows", ("walk", (ring,), tuple(
        (0, origin, t) for t in (254, 2, *range(256)) for origin in starts))
    # After crossing the full budget the old prefix still answers some
    # requests. A distant request then requires a larger table.
    yield "covered-after-threshold", ("sum", (series[:4096],), (
        (0, 0, 1024), (0, 1024, 2048), (0, 3072, 4096),
        (0, 512, 2560), (0, 2047, 2048), (0, 512, 2561)))

    # An adversarial stop just after paying for a larger index.
    yield "late-purchase", ("sum", (series[:4096],), (
        (0, 0, 1024), (0, 1024, 2048), (0, 3072, 4096), (0, 0, 1)))


def verify(tag, job, methods, saved):
    expected = methods[0](job)
    element = bool if job[0] == "recent" else int
    assert type(expected) is tuple and len(expected) == len(job[2]), tag
    assert all(type(x) is element for x in expected), tag
    for method in methods[1:]:
        actual = method(job)
        assert type(actual) is tuple and len(actual) == len(expected), (tag, method)
        for i, (a, b) in enumerate(zip(actual, expected)):
            assert type(a) is type(b) and a == b, (tag, method, i, a, b)
        saved.append((actual, expected))
    return len(expected)


class CountedSource(tuple):
    """Count source entries read by the four examples after plain tuple tests."""

    reads = 0

    def __iter__(self):
        for item in super().__iter__():
            self.reads += 1
            yield item

    def __getitem__(self, key):
        result = super().__getitem__(key)
        self.reads += len(result) if isinstance(key, slice) else 1
        return result

    def index(self, value, start=0):
        try:
            pos = super().index(value, start)
        except ValueError:
            self.reads += len(self) - start
            raise
        self.reads += pos - start + 1
        return pos


def count_reads(job, method, expected):
    kind, versions, requests = job
    source = CountedSource(versions[0])
    assert method((kind, (source,), requests)) == expected
    return source.reads


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected trial.py and competitor.py")
    trial = load("trial", sys.argv[1])
    rival = load("competitor", sys.argv[2])
    methods = trial.direct, trial.strong, trial.optimized, rival.competitor, improved
    saved = []
    replies = jobs = 0
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            kind, versions, requests = payload
            tag = f"seed {seed} {name}"
            replies += verify(tag, payload, methods, saved)
            replies += verify(tag + " reverse", (kind, versions, requests[::-1]),
                              methods, saved)
            jobs += 2
            print(tag, len(requests), "forward and reverse passed")
    examples = {
        "cluster": (16384, 768),
        "tail": (16384, 768),
        "three-origins": (24512, 1152),
        "late-purchase": (3073, 8192),
    }
    for tag, payload in edges():
        replies += verify(tag, payload, methods, saved)
        jobs += 1
        print(tag, len(payload[2]), "passed")
        if tag in examples:
            expected = trial.direct(payload)
            reads = tuple(count_reads(payload, fn, expected) for fn in methods[-2:])
            assert reads == examples[tag], (tag, reads)
            print("  source entries for full budget and partial coverage", *reads)
    assert all(reply == expected for reply, expected in saved)
    print(jobs, "jobs,", replies, "typed replies per method,", len(saved),
          "saved tuples rechecked")


if __name__ == "__main__":
    main()
