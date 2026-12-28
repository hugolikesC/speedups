"""Run with python3 -B check.py PATH_TO_TRUSTED_TRIAL.py."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from math import gcd
from pathlib import Path
from random import Random


def _read_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _equal(got, wanted):
    assert type(got) is type(wanted)
    if type(wanted) is tuple:
        assert len(got) == len(wanted)
        for x, y in zip(got, wanted):
            _equal(x, y)
    else:
        assert type(wanted) in (int, bytes) and got == wanted


def _outline(points):
    """Interpolate both coordinates independently and sum unit area terms."""
    x, y = points[0]
    moves, area = bytearray(), 0
    for u, v in points[1:]:
        dx, dy = u-x, v-y
        n = max(abs(dx), abs(dy))
        a, b = x, y
        for j in range(1, n+1):
            px = (2*j*abs(dx)+n)//(2*n)
            py = (2*j*abs(dy)+n)//(2*n)
            p = a-px if dx < 0 else a+px
            q = b-py if dy < 0 else b+py
            moves.append(4+(p-x)+3*(q-y))
            area += x*q-y*p
            x, y = p, q
    return bytes(moves), area + x*points[0][1] - y*points[0][0]


def _index(files):
    out = []
    for rows, groups in files:
        previous = total = 0
        data = bytearray()
        for j in range(1, groups+1):
            end = j*rows//groups
            delta = end-previous
            while True:
                delta, digit = divmod(delta, 128)
                data.append(digit + 128*bool(delta))
                if not delta:
                    break
            previous = end
            total += end
        out.append((bytes(data), total))
    return tuple(out)


def _frames(job):
    n, base, rate, phase, lanes, lane, first = job
    data = bytearray(n)
    kept = position_sum = 0
    for i in range(n):
        if (phase+i*rate) % base >= base-rate:
            data[i] = 1+(lane+i) % lanes
            kept += 1
            position_sum += first+i
    cursor = first+n, (phase+n*rate) % base, (lane+n) % lanes
    return bytes(data), cursor, kept, position_sum


def _rotations(impl):
    checks = 0
    for n in range(1, 26):
        for a in range(n+1):
            word, copies, inv = impl._primitive(n-a, a, b"\0", b"\1")
            assert copies == gcd(n, a)
            p = n//copies
            assert len(word) == p
            assert (inv*(a//copies)) % p == 1 % p
            for h in range(n):
                j = (h//copies)*inv % p
                rotated = (word[j:]+word[:j])*copies
                expected = bytes(int((i*a+h) % n >= n-a) for i in range(n))
                _equal(rotated, expected)
                checks += 1
    return checks


def _windows(impl):
    # Vary all phases and every nonconstant prefix through three periods.
    checks = 0
    for base in range(2, 19):
        for rate in range(1, base):
            for phase in range(base):
                bits = bytearray()
                count = moment = 0
                for i in range(3*base+1):
                    bit = int((phase+i*rate) % base >= base-rate)
                    bits.append(bit)
                    count += bit
                    moment += i*bit
                    if 0 < count < i+1:
                        got = impl._section(i+1, base-rate, rate, phase, count, b"\1")
                        _equal(got, (bytes(bits), moment))
                        checks += 1
    return checks


def _short_edges(points):
    tiny = ticks = immediate = 0
    for (x, y), (u, v) in zip(points, points[1:]):
        m, n = sorted((abs(x-u), abs(y-v)))
        if 0 < n < 12:
            tiny += 1
            ticks += n
            immediate += m in (0, 1, n-1, n) or 2*m == n
    return tiny, ticks, immediate


def main(path):
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    impl = _read_module("candidate", Path(__file__).with_name("competitor.py"))
    sample = _read_module("reference", path)
    methods = (impl.competitor, sample.direct, sample.strong, sample.optimized)
    oracles = {"outline": _outline, "index": _index, "frames": _frames}
    count = 0

    def verify(job):
        nonlocal count
        before = repr(job)
        expected = oracles[job[0]](job[1])
        results = []
        for run in methods:
            got = run(job)
            _equal(got, expected)
            assert repr(job) == before
            results.append(got)
        count += 1
        return expected, results

    saved = []
    for seed in (1, 2):
        cases = sample.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for key, job in cases.items():
            saved.append(verify(job))
            print(seed, key, "complete values and types matched")
            if job[0] == "outline":
                print("  short edges, ticks and short edges using closed forms",
                      _short_edges(job[1]))

    for dx in range(-9, 10):
        for dy in range(-9, 10):
            verify(("outline", ((7, -2), (7+dx, -2+dy))))
    huge = 1 << 104
    verify(("outline", ((huge, -huge),)))
    zigzag = ((0, 0), (0, 0), (1001, 997), (500, -7), (18, -7), (-36, 2))
    for points in (zigzag, zigzag[::-1], zigzag + zigzag[:1]):
        verify(("outline", tuple((huge+x, y-huge) for x, y in points)))
    verify(("index", ()))
    sizes = (0, 1, 126, 127, 128, 16383, 16384, (1 << 84)-1, 1 << 224)
    for g in range(1, 33):
        records = tuple((s*g + r, g) for s in sizes for r in (0, 1 % g, g//2, g-1))
        verify(("index", records))

    for b in range(1, 11):
        for a in range(b+1):
            for h in range(b):
                for n in range(18):
                    lanes = (1, 2, 3, 7, 255)[(n+h+a) % 5]
                    verify(("frames", (n, b, a, h, lanes, lanes-1, 37)))
    for b in (47, 10007, (1 << 248)-17):
        for a in (0, 1, b//3, b//2+1, b-1, b):
            for phase in (0, b//2, b-1):
                verify(("frames", (769, b, a, phase, 255, 254, huge)))
    # Exercise deeper continued fractions, arbitrary phases and nonperiodic tails.
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(80):
            b = rng.randrange(1, 1 << rng.randrange(8, 245))
            lanes = rng.randrange(1, 256)
            job = (rng.randrange(11, 1025), b, rng.randrange(b+1),
                   rng.randrange(b), lanes, rng.randrange(lanes), huge)
            verify(("frames", job))
        chain = tuple((rng.randrange(-240, 241), rng.randrange(-300, 301))
                      for _ in range(48))
        verify(("outline", chain))
    for expected, results in saved:
        for got in results:
            _equal(got, expected)
    print(count, "full payloads,", _rotations(impl), "primitive rotations and",
          _windows(impl), "finite windows passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
