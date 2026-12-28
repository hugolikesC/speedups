"""Independent integer replay and a test for pairing on a coarser grid."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations_with_replacement, product
from math import gcd
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replay(payload):
    kind, settings, records = payload
    result = []
    if kind == "raster":
        low, high = settings
        for top, bottom, l0, r0, l1, r1 in records:
            height = bottom - top
            count = 0
            for row in range(max(low, top), min(high, bottom)):
                weight = 2 * (row - top) + 1
                other = 2 * height - weight
                left = other * l0 + weight * l1
                right = other * r0 + weight * r1
                for x in range(min(l0, l1), max(r0, r1)):
                    count += left <= (2 * x + 1) * height < right
            result.append(count)
    elif kind == "storage":
        block, size = settings
        for n, step in records:
            blocks = slack = 0
            for _ in range(n):
                size += step
                assert size >= 0
                full, remainder = divmod(size, block)
                blocks += full + (remainder != 0)
                slack += (-size) % block
            result.append((size, blocks, slack))
    elif kind == "shutter":
        period, phase = settings
        for n, step, opening, width in records:
            end = opening + width
            hits = 0
            for _ in range(n):
                hits += opening <= phase < end or phase < end - period
                phase = (phase + step) % period
            result.append((hits, phase))
    elif kind == "dimmer":
        level = settings
        for duration, target, shown in records:
            total = sum(((duration - i) * level + i * target) // duration
                        for i in range(shown))
            level = ((duration - shown) * level + shown * target) // duration
            result.append((level, total))
    else:
        raise ValueError(kind)
    return tuple(result)


def storage_pair(block, size, n, step):
    """Return a certificate for the whole record, or decline the shortcut."""
    if n <= 4 or step == 0:
        return None
    g = gcd(block, step)
    first, last = size + step, size + n * step
    first_grid = -(-first // g)
    last_grid = -(-last // g)
    q, r = divmod(first_grid + last_grid - 1, block // g)
    if r:
        return None
    blocks = n * (q + 1) // 2
    return last, blocks, blocks * block - n * (first + last) // 2


def shutter_pair(period, phase, n, step, opening, width):
    """Project an arbitrary pulse onto the phase class the samples can visit."""
    if n <= 2:
        return None
    g = gcd(period, step)
    m = period // g
    start, offset = divmod(phase - opening, g)
    allowed = (width - offset + g - 1) // g
    if allowed == 0:
        hits = 0
    elif allowed == m:
        hits = n
    elif 2 * allowed == m and (2 * start + (n - 1) * (step // g) + 1) % m == 0:
        hits = n // 2
    else:
        return None
    return hits, (phase + n * step) % period


def exact(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is tuple:
        return len(left) == len(right) and all(exact(a, b) for a, b in zip(left, right))
    return left == right


def restart(kind, settings, previous):
    if kind == "raster":
        return settings
    if kind == "storage":
        return settings[0], previous[0]
    if kind == "shutter":
        return settings[0], previous[1]
    return previous[0]


def mismatch(fn, payload, answer, expected):
    kind, settings, records = payload
    if type(answer) is not tuple or len(answer) != len(records):
        raise AssertionError((fn.__name__, kind, "outer shape", settings, len(records)))
    for i, (got, want) in enumerate(zip(answer, expected)):
        if not exact(got, want):
            state = settings if i == 0 else restart(kind, settings, expected[i - 1])
            isolated = kind, state, (records[i],)
            if not exact(fn(isolated), (want,)):
                raise AssertionError((fn.__name__, isolated, got, want))
            raise AssertionError((fn.__name__, "prefix", kind, settings, records[:i + 1],
                                  got, want))


class Audit:
    def __init__(self, original, proposal):
        self.methods = (original.direct, proposal.improved)
        self.jobs = self.records = 0
        self.saved = []
        self.accepted = {"storage": 0, "shutter": 0}
        self.tried = dict.fromkeys(self.accepted, 0)
        self.extra = dict.fromkeys(self.accepted, 0)

    def run(self, kind, settings, records, keep=False):
        payload = kind, settings, tuple(records)
        expected = replay(payload)
        replies = []
        for fn in self.methods:
            got = fn(payload)
            if not exact(got, expected):
                mismatch(fn, payload, got, expected)
            replies.append(got)
        if keep or self.jobs % 37 == 0:
            self.saved.append((expected, replies))
        self.jobs += 1
        self.records += len(expected)

        if kind in self.accepted:
            fn = storage_pair if kind == "storage" else shutter_pair
            for record, want in zip(payload[2], expected):
                m, start = settings
                n, step = record[:2]
                if kind == "storage":
                    eligible = n > 4 and step != 0
                    raw_fold = (2 * start + (n + 1) * step - 1) % m == 0
                else:
                    opening, width = record[2:]
                    eligible = n > 2
                    paired = 2 * (start - opening) + (n - 1) * step
                    raw_fold = width in (0, m) or (2 * width == m and (paired + 1) % m == 0)
                self.tried[kind] += eligible
                answer = fn(*settings, *record)
                if answer is not None:
                    assert exact(answer, want), (kind, settings, record, answer, want)
                    self.accepted[kind] += 1
                    self.extra[kind] += not raw_fold
                settings = restart(kind, settings, want)
        return expected

    def finish(self):
        for expected, replies in self.saved:
            assert all(exact(reply, expected) for reply in replies), "retained reply changed"
        print("jobs", self.jobs, "records", self.records, "retained pairs", len(self.saved))
        for kind in self.accepted:
            print(kind, "eligible", self.tried[kind], "verified", self.accepted[kind],
                  "outside raw endpoint and constant-width tests", self.extra[kind])


def small_tests(audit):
    for op, state in (("raster", (0, 1)), ("storage", (1, 0)),
                      ("shutter", (1, 0)), ("dimmer", 0)):
        audit.run(op, state, ())

    edges = tuple(combinations_with_replacement(range(-2, 3), 2))
    for height in range(1, 7):
        faces = tuple((-2, height - 2, *left, *right)
                      for left, right in product(edges, repeat=2))
        for window in combinations_with_replacement(range(-2, height - 1), 2):
            audit.run("raster", window, faces)

    for block in range(1, 9):
        for initial in range(3 * block):
            batches = []
            for step, n in product(range(block + 2), range(11)):
                batches.extend(((n, step), (n, -step)))
            audit.run("storage", (block, initial), batches)

    for period in range(1, 9):
        for step in range(period + 2):
            phase = 0
            bursts = []
            for offset, width, n in product(range(period), range(period + 1),
                                            range(2 * period + 3)):
                opening = (phase - offset) % period
                bursts.append((n, step, opening, width))
                phase = (phase + n * step) % period
            audit.run("shutter", (period, 0), bursts)

    for level in range(6):
        cues = []
        for target, duration in product(range(7), range(1, 18)):
            for shown in range(duration + 1):
                cues.extend(((duration, target, shown), (1, level, 1)))
        audit.run("dimmer", level, cues, keep=True)
    print("small sweep", audit.jobs, "jobs", audit.records, "records")


def boundaries(audit):
    big = 2**150 + 7
    faces = ((-9, 48, -6, 4, 1, 3), (-13, 60, -5, 3, 2, 3),
             (0, 57, -3, -3, -7, 4), (-80, -1, -2, 1, -3, 5))
    translated = tuple(tuple(c + big for c in face) for face in faces)
    for low, high in ((0, 44), (-20, 2), (7, 40), (1, 8)):
        base = audit.run("raster", (low, high), faces, keep=True)
        shifted = audit.run("raster", (low + big, high + big), translated)
        assert exact(shifted, base)
    audit.run("storage", (big, 0), ((39, big + 1), (39, -big - 1), (0, -big)))
    audit.run("shutter", (big, big - 1), ((5, big**2 + 1, big - 2, 5),
                                         (0, big, 0, big), (73, big // 3, 4, big // 2)))
    audit.run("dimmer", big, ((121, 0, 113), (159, big + 4, 158), (100, 0, 92),
                              (big, 2 * big + 1, 77), (31, 2, 0)))

    # Partial raw pulses can contain none or all of a sampled phase class.
    only = ((97, 64 * 53, 0, 8), (97, 64 * 53, 0, 64 * 256 - 8))
    answer = audit.run("shutter", (64 * 256, 32), only, keep=True)
    assert tuple(row[0] for row in answer) == (0, 97)


def lower_bound(m, a, n):
    """Certified minimum tail rounds for the specified storage family."""
    rounds = 0
    while n > 4:
        assert 2 * m <= 5 * a and 2 * a <= m
        n = 2 * n // 5
        m, a = a, m % a
        rounds += 1
    return rounds


def scaling(audit):
    # Even moduli and odd coprime steps admit both endpoint equations.
    # Successive denominators 2, 5, 12, ... give repeated small quotients.
    a, m = 1, 2
    family = []
    for _ in range(5):
        a, m = m, 2 * m + a
        a, m = m, 2 * m + a
        n = 2 * (m // 4)
        family.append((m, a, n, lower_bound(m, a, n)))
    family.append((1024, 425, 500, None))

    for m, a, n, rounds in family:
        assert n > 4 and 2 * n <= m and gcd(a, m) == 1
        size = m + ((1 - (n + 1) * a) % m) // 2
        phase = ((-1 - (n - 1) * a) % m) // 2
        assert (2 * size + (n + 1) * a - 1) % m == 0
        assert (2 * phase + (n - 1) * a + 1) % m == 0
        original = audit.run("storage", (m, size), ((n, a),), keep=True)[0]
        light = audit.run("shutter", (m, phase), ((n, a, 0, m // 2),), keep=True)[0]

        for unit, short, offset in ((64, 0, 0), (64, 17, 21), (2**130, 1, 9)):
            block, step = unit * m, unit * a
            start, initial = size * unit - short, phase * unit + offset
            width = block // 2 - (1 if offset else 0)
            assert (2 * start + (n + 1) * step - 1) % block != 0
            assert (2 * initial + (n - 1) * step + 1) % block != 0
            stored = audit.run("storage", (block, start), ((n, step),), keep=True)[0]
            pulse = audit.run("shutter", (block, initial), ((n, step, 0, width),),
                              keep=True)[0]
            end, blocks, slack = original
            assert exact(stored, (unit * end - short, blocks, unit * slack + short * n))
            assert exact(pulse, (light[0], unit * light[1] + offset))
            assert exact(storage_pair(block, start, n, step), stored)
            assert exact(shutter_pair(block, initial, n, step, 0, width), pulse)
        print("grid", m, "step", a, "samples", n, "storage round lower bound", rounds or "n/a",
              "blocks", original[1], "hits", light[0])


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected trial.py and improved.py")
    audit = Audit(load("trial", sys.argv[1]), load("proposal", sys.argv[2]))
    small_tests(audit)
    boundaries(audit)
    scaling(audit)
    audit.finish()


if __name__ == "__main__":
    main()
