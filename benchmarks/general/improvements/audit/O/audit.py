"""Independent byte-column checks and a fixed-manifest repricing experiment."""

from bisect import bisect_right
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def _load(name, filename):
    """Import one of the two previously inspected, trusted sources."""
    spec = spec_from_file_location(name, filename)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(block):
    kind, rules, cols = block
    n = len(cols[0])
    assert all(type(c) is bytes and len(c) == n for c in cols)
    result = bytearray(n)
    if kind == "rate":
        base, step, zone, fees = rules
        assert step > 0 and min(base, zone, min(fees)) >= 0
        assert 1 <= len(fees) <= 256
        assert base + 255 // step + 7 * zone + max(fees) <= 255
        # Count crossed weight and distance boundaries independently.
        masses = tuple(range(step, 256, step))
        bands = (32, 64, 96, 128, 160, 192, 224)
        for i, (w, d, service) in enumerate(zip(*cols)):
            result[i] = (base + fees[service] + bisect_right(masses, w)
                         + zone * bisect_right(bands, d))
    elif kind == "meeting":
        assert len(cols) == 4 and rules is None
        for i, row in enumerate(zip(*cols)):
            for t in range(7):
                pair = 3 << t
                if row[-1] & pair == pair and sum(x & pair == pair for x in row[:3]) >= 2:
                    result[i] += 1 << t
    elif kind == "stencil":
        assert 0 <= rules <= 256
        for i, level in enumerate(cols[2]):
            result[i] = cols[int(level >= rules)][i]
    elif kind == "switches":
        assert len(cols) == 2 and rules is None
        for i, (x, y) in enumerate(zip(*cols)):
            for bit in (1, 2, 4, 8, 16, 32, 64, 128):
                if x & bit != y & bit:
                    result[i] += bit
    else:
        raise ValueError(kind)
    return bytes(result)


def _bands(columns):
    """Observed minimum and maximum distance band for each used service."""
    spans = {}
    for distance, service in zip(columns[1], columns[2]):
        b = distance // 32
        if service in spans:
            low, high = spans[service]
            if b < low:
                spans[service] = b, high
            elif b > high:
                spans[service] = low, b
        else:
            spans[service] = b, b
    return spans


def _equivalent(first, second, spans):
    """Exact for equal steps and the same immutable manifest."""
    a, step, z, fee = first
    b, other_step, y, extra = second
    if step != other_step:
        return False
    for service, (low, high) in spans.items():
        if z != y and low != high:
            return False
        if a + fee[service] + low * z != b + extra[service] + low * y:
            return False
    return True


def compact(payload):
    """Certify consecutive repricings, passing all other blocks through."""
    unique = []
    positions = []
    spans = None
    for block in payload:
        kind, rules, columns = block
        reuse = False
        if (kind == "rate" and unique and unique[-1][0] == "rate"
                and columns is unique[-1][2] and rules[1] == unique[-1][1][1]):
            old = unique[-1][1]
            if rules == old:
                reuse = True
            else:
                if spans is None:
                    spans = _bands(columns)
                reuse = _equivalent(old, rules, spans)
        else:
            spans = None
        if not reuse:
            unique.append(block)
        positions.append(len(unique) - 1)
    return tuple(unique), tuple(positions)


def _check_reply(name, result, expected):
    if type(result) is not tuple or len(result) != len(expected):
        raise AssertionError((name, "reply container or length", type(result)))
    for i, (actual, wanted) in enumerate(zip(result, expected)):
        if type(actual) is not bytes or actual != wanted:
            raise AssertionError((name, "block", i, type(actual), actual, wanted))


def weight_domain():
    ascending = bytes(range(256))
    columns = (ascending, ascending, ascending)
    backward = tuple(c[::-1] for c in columns)
    for step in (*range(1, 257), 257, 1 << 512):
        budget = 255 - 255 // step
        zone = budget // 14
        base = (budget - 7 * zone) // 2
        top_fee = budget - 7 * zone - base
        fees = tuple(top_fee * i // 255 for i in range(256))
        rules = (base, step, zone, fees)
        yield "rate", rules, columns
        yield "rate", rules, backward


def small_blocks():
    # Keep the same manifest through shortcut, setup and cached paths.
    w = bytes((255, 0, 254, 1, 128, 32, 2, 64, 8, 3, 4, 0))
    d = bytes((255, 0, 31, 32, 63, 64, 95, 96, 127, 128, 224, 0))
    s = bytes((0, 1)) * 6
    columns = w, d, s
    rules = (9, 3, 7, (2, 11))
    for settings in (rules, (0, 1, 0, (0, 0)), (2, 256, 0, (4, 4)),
                     (5, 512, 0, (0, 12)), (7, 2, 0, (8, 8)),
                     (7, 256, 4, (7, 7)), (7, 5, 2, (9, 9))):
        yield "rate", settings, columns
    yield "rate", rules, (w, d, s[::-1])
    yield "rate", rules, tuple(c[:-1] for c in columns)
    yield "rate", rules, (b"",) * 3


def _supports():
    # All subsets of the product of two services and three distance bands.
    points = tuple(product((0, 1), (0, 1, 2)))
    initial = (1, 8, 2, (5, 5))
    for mask in range(1 << len(points)):
        pairs = [p for i, p in enumerate(points) if mask & (1 << i)]
        cols = (bytes(range(len(pairs))), bytes(32 * b for _, b in pairs),
                bytes(s for s, _ in pairs))
        spans = _bands(cols)
        anchor = ("rate", initial, cols)
        answer = reference(anchor)
        blocks = [anchor]
        for z, x, y in product((1, 2, 3), range(3, 8), range(3, 8)):
            candidate = ("rate", (1, 8, z, (x, y)), cols)
            same = _equivalent(initial, candidate[1], spans)
            if same != (answer == reference(candidate)):
                raise AssertionError(("band test", anchor, candidate))
            blocks.append(candidate)
        yield tuple(blocks)


def manifest(perturb):
    # Each service normally operates within one distance band.
    n = 1024
    services = bytes((5 * i + 2) % 8 for i in range(n))
    bands = tuple((3 * s + 1) % 8 for s in range(8))
    distances = bytearray(32 * bands[s] + (i // 8) % 32 for i, s in enumerate(services))
    if perturb:
        distances[-1] ^= 32
    columns = bytes((37 * i + 11) % 256 for i in range(n)), bytes(distances), services
    jobs = []
    for j in range(16):
        base, zone = 3 + j % 5, 1 + j % 8
        fees = tuple(96 + s - base - zone * bands[s] for s in range(8))
        jobs.append(("rate", (base, 4, zone, fees), columns))
    return tuple(jobs)


def mixed():
    # Interleave other operations between active rate tables and displace
    # the last packed columns using equal and unequal lengths.
    rates = tuple(small_blocks())
    for n in (0, 1, 11, 12, 13, 31, 32, 511, 512, 513):
        a = bytes((k * 7) % 256 for k in range(n))
        b = bytes((255 - k * 3) % 256 for k in range(n))
        c = bytes((137 + k * 11) % 256 for k in range(n))
        narrow = bytes(255 if k in (1, 3, 5) else 0 for k in range(n))
        yield rates[0]
        yield "meeting", None, (a, b, c, b)
        yield "switches", None, (a, b)
        yield "stencil", 128, (a, b, narrow)
        yield rates[8]
        yield "switches", None, (b, b)
        yield "meeting", None, (b, b, a, bytes(n))
        yield "stencil", 256, (a, b, c)
        yield rates[3]
        yield "meeting", None, (a, b, c, c)
        yield "stencil", 128, (a, b, c)
        yield "switches", None, (b, c)
        yield rates[7]
        yield "switches", None, (b, a)
        yield "meeting", None, (c, a, c, b)
        yield "stencil", 0, (b, c, narrow)
        yield rates[0]


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected the original and improved module files in order")
    direct = _load("original", sys.argv[1]).direct
    improved = _load("candidate", sys.argv[2]).improved
    saved = []
    blocks = lanes = 0

    def check(name, payload):
        nonlocal blocks, lanes
        expected = tuple(map(reference, payload))
        retained, locations = compact(payload)
        try:
            original = direct(payload)
            actual = improved(payload)
            _check_reply(name + " direct", original, expected)
            _check_reply(name + " improved", actual, expected)
            reduced = improved(retained)
            _check_reply(name + " compact", reduced, tuple(map(reference, retained)))
            expanded = tuple(reduced[i] for i in locations)
            _check_reply(name + " expanded", expanded, expected)
        except Exception:
            print("failed input", name, repr(payload))
            raise
        saved.append((name, original, actual, expanded, expected))
        blocks += len(expected)
        lanes += sum(map(len, expected))
        return actual, len(retained)

    check("empty", ())
    domain, _ = check("weight domain", tuple(weight_domain()))
    for i in range(0, len(domain), 2):
        assert domain[i][-1] == 255 and domain[i][::-1] == domain[i + 1]
    print("weight steps", len(domain) // 2, "all byte weights in both orders")
    choices = tuple(small_blocks())
    for i, job in enumerate(product(choices, repeat=3)):
        check(f"triple {i}", job)
    print("ordered triples", len(choices) ** 3)
    for i, job in enumerate(_supports()):
        check(f"support {i}", job)
    print("service and band sets", 64, "equivalence comparisons", 64 * 75)
    stream = tuple(mixed())
    check("mixed", stream)
    check("mixed reverse", stream[::-1])
    for change in (False, True):
        job = manifest(change)
        result, kept = check(f"repricing {change}", job)
        assert kept == (16 if change else 1)
        assert all(sum(x != y for x, y in zip(a, b)) == int(change)
                   for a, b in zip(result, result[1:]))
        print("perturbed", change, "blocks", len(job), "retained", kept,
              "distinct answers", len(set(result)))
    for name, old, new, expanded, expected in saved:
        for answer in (old, new, expanded):
            _check_reply(name + " retained", answer, expected)
    print("PASS", len(saved), "payloads", blocks, "blocks", lanes, "output bytes per method")


if __name__ == "__main__":
    main()
