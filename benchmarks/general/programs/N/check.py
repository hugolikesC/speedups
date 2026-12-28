"""Independent literal replay, boundary tests and counts. Run python3 -B check.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random


def _load():
    spec = spec_from_file_location("standalone_trial", Path(__file__).with_name("trial.py"))
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    return trial


trial = _load()


def _types(x, depth=0):
    if type(x) is tuple:
        assert depth < 12
        for child in x:
            _types(child, depth+1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert x is None or type(x) in (bool, bytes)


def _oracle(payload, pixels=False):
    task, setup, events = payload
    out = []
    if task == "raster":
        lo, hi = setup
        for y0, y1, l0, r0, l1, r1 in events:
            h = y1-y0
            count = 0
            for y in range(max(lo, y0), min(hi, y1)):
                v = 2*(y-y0)+1
                u = 2*h-v
                left, right = l0*u+l1*v, r0*u+r1*v
                if pixels:
                    count += sum(left <= (2*x+1)*h < right
                                 for x in range(min(l0, l1)-1, max(r0, r1)+1))
                else:
                    # Ceiling division via negative floor, directly at each row.
                    count += (h-left)//(2*h) - (h-right)//(2*h)
            out.append(count)
    elif task == "storage":
        capacity, size = setup
        for n, change in events:
            blocks = slack = 0
            for _ in range(n):
                size += change
                allocated = -(-size//capacity)
                blocks += allocated
                slack += allocated*capacity-size
            out.append((size, blocks, slack))
    elif task == "shutter":
        period, phase = setup
        for n, step, start, width in events:
            hits = 0
            for _ in range(n):
                hits += (start <= phase < start+width or phase < start+width-period)
                phase = (phase+step) % period
            out.append((hits, phase))
    elif task == "dimmer":
        level = setup
        for length, goal, shown in events:
            duty = sum(((length-i)*level + i*goal)//length for i in range(shown))
            level = ((length-shown)*level + shown*goal)//length
            out.append((level, duty))
    else:
        raise ValueError(task)
    return tuple(out)


def _verify(payload, pixels=False):
    before = repr(payload)
    expected = _oracle(payload, pixels)
    assert len(before) < 2**20 and len(repr(expected)) < 2**20
    _types(payload)
    saved = []
    for method in (trial.optimized, trial.direct, trial.strong):
        result = method(payload)
        _types(result)
        assert result == expected and repr(result) == repr(expected), (payload[0], method)
        assert repr(payload) == before
        saved.append(result)
    return saved, expected


def _arithmetic():
    def test(n, m, a, b):
        expected = sum((i*a+b)//m for i in range(n))
        for method in (trial._scan, trial._control, trial.floor_total):
            assert method(n, m, a, b) == expected, (method, n, m, a, b)

    for args in product((0, 1, 2, 3, 8, 9, 10, 15, 16, 17, 21),
                        range(1, 13), range(-16, 17), (-17, -1, 0, 1, 18)):
        test(*args)
    # A quotient can increase at the first point outside the requested range.
    for m in (19, 32, 65, 127):
        for n, a, shift in product((9, m//2, m-1, m+9),
                                   (1, -1, m//2, m//2+1, 2*m+1), (-1, 0, 1)):
            test(n, m, a, shift-n*a)
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(512):
            m = rng.randrange(1, 1 << rng.randrange(2, 80))
            test(rng.randrange(9, 256), m, rng.randrange(-3*m, 3*m),
                 rng.randrange(-(1 << 100), 1 << 100))


def _applications():
    # Cross-check ties at both pixel centers and edges with explicit enumeration.
    ends = [(a, b) for a in range(-2, 3) for b in range(a, 3)]
    faces = tuple((-1, h-1, a, b, c, d)
                  for h, (a, b), (c, d) in product((1, 2, 5, 11), ends, ends))
    for window in ((-3, 12), (1, 7), (4, 4)):
        _verify(("raster", window, faces), True)
    _verify(("storage", (4, 0), ((0, 3), (24, 1), (6, -4), (3, 0), (12, 5))))
    _verify(("shutter", (7, 6), tuple(product((0, 1, 39), (0, 1, 7, 8),
                                            (0, 3, 6), (0, 1, 2, 7)))))
    _verify(("dimmer", 15, ((1, 0, 0), (5, 0, 2), (16, 7, 14), (19, 8, 19))))
    # Force long fades through the same kernel as the other three applications.
    _verify(("dimmer", 4095, ((2048, 0, 1711), (3001, 812, 3001), (2500, 200, 2251))))


def _split(payload, expected):
    """Stop mid-job, expose the carried state and restart as an independent job."""
    task, settings, records = payload
    mid = len(records)//2
    for run in (trial.direct, trial.strong, trial.optimized):
        head = run((task, settings, records[:mid]))
        assert head == expected[:mid]
        restart = settings
        if task == "storage":
            restart = settings[0], head[-1][0]
        elif task == "shutter":
            restart = settings[0], head[-1][1]
        elif task == "dimmer":
            restart = head[-1][0]
        tail = run((task, restart, records[mid:]))
        assert head + tail == expected


def _counts(payload, method, expected):
    # Use a fresh module for diagnostics. Keep the benchmark functions uninstrumented.
    lab = _load()
    scan = lab._scan
    gcd = lab.gcd
    terms = divisions = periods = 0

    def counted_scan(n, m, a, b):
        nonlocal terms
        terms += n
        return scan(n, m, a, b)

    def counted_divmod(a, b):
        nonlocal divisions
        divisions += 1
        return divmod(a, b)

    def counted_gcd(a, b):
        nonlocal periods
        periods += 1
        return gcd(a, b)

    lab._scan, lab.divmod, lab.gcd = counted_scan, counted_divmod, counted_gcd
    assert getattr(lab, method)(payload) == expected
    return terms, divisions, periods


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    _arithmetic()
    _applications()
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    retained, previous = [], {}
    print("seed case     scan terms (direct, strong, optimized)   divmod calls (strong, optimized)   gcd calls each")
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for key, data in jobs.items():
            _verify((*data[:2], ()))
            answers, ref = _verify(data)
            _split(data, ref)
            retained.append((answers, ref))
            assert ref != previous.get(key)
            previous[key] = ref
            d, s, o = (_counts(data, method, ref) for method in ("direct", "strong", "optimized"))
            assert s[2] == o[2] and d[1:] == (0, 0)
            print(seed, key, (d[0], s[0], o[0]), (s[1], o[1]), s[2])
    assert all(result == ref for replies, ref in retained for result in replies)
    print("All arithmetic, full ordered results, input shapes and saved replies agree.")


if __name__ == "__main__":
    main()
