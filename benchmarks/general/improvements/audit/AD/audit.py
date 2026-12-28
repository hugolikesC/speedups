"""Audit packed filters and test exact prefix recovery after a broken stride."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


FIELDS = {"clear": (4, 3), "orders": (8, 4), "cycles": (2, 0)}
WINDOW = 4096


def load_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    op, data, low, high = job
    if op == "cycles":
        spans = []
        begin = None
        total = 0
        for p in range(0, len(data), 2):
            if low <= data[p] <= high:
                if begin is None:
                    begin = p // 2
                total += data[p + 1]
            elif begin is not None:
                spans.append((begin, p // 2, total))
                begin = None
                total = 0
        if begin is not None:
            spans.append((begin, len(data) // 2, total))
        return tuple(spans)
    output = bytearray()
    if op == "clear":
        for p in range(0, len(data), 4):
            pixel = data[p:p + 4]
            output.extend(bytes(4) if low <= pixel[3] <= high else pixel)
    else:
        for p in range(0, len(data), 8):
            line = data[p:p + 8]
            if low <= line[4] <= high:
                output.extend(line)
    return bytes(output)


def compare(label, op, answer, expected):
    if op == "cycles":
        if type(answer) is not tuple or any(
            type(row) is not tuple or len(row) != 3 or
            any(type(number) is not int for number in row) for row in answer
        ):
            raise AssertionError((label, "wrong cycle types"))
    elif type(answer) is not bytes:
        raise AssertionError((label, "wrong byte type"))
    if answer != expected:
        i = next((i for i, pair in enumerate(zip(answer, expected))
                  if pair[0] != pair[1]), min(len(expected), len(answer)))
        raise AssertionError((label, i, answer[i:i + 2], expected[i:i + 2]))


def live_flags(job):
    op, data, low, high = job
    width, offset = FIELDS[op]
    table = bytes(255 if (low <= x <= high) != (op == "clear") else 0
                  for x in range(256))
    return data[offset::width].translate(table)


def prefix(flags, a, full):
    """At a singleton, return the maximal verified prefix of four or more periods."""
    size = min(len(flags) - a, WINDOW)
    second = flags.find(255, a + 2, a + size // 4 + 1)
    if second < 0:
        return None
    step = second - a
    unit = flags[a:second]
    if not flags.startswith(unit * 4, a):
        return None
    good = 4
    periods = size // step
    while good < periods:
        # Keep the clean case to two comparisons. Within an already
        # attempted region, charge each new block to the verified prefix.
        count = periods - good if full else min(good, periods - good)
        if flags.startswith(unit * count, a + good * step):
            good += count
            continue
        # The first imperfect period lies in this rejected block.
        bad = good + count
        while bad - good > 1:
            mid = (good + bad) // 2
            if flags.startswith(unit * (mid - good), a + good * step):
                good = mid
            else:
                bad = mid
        break
    return a + good * step, step


def regions(flags):
    """Yield ordinary spans with step one and verified singleton groups otherwise."""
    a = flags.find(255)
    next_try = full_after = 0
    delay = 1
    while a >= 0:
        b = flags.find(0, a + 1)
        if b < 0:
            yield a, len(flags), 1
            return
        match = None
        if b == a + 1 and a >= next_try:
            match = prefix(flags, a, a >= full_after)
            if not match:
                next_try = a + delay
                delay = min(WINDOW, 2 * delay)
        if match:
            stop, step = match
            delay = 1
            if a >= full_after:
                full_after = a + min(len(flags) - a, WINDOW) // step * step
            yield a, stop, step
            a = flags.find(255, stop)
        else:
            yield a, b, 1
            a = flags.find(255, b + 1)


def recovered(op, data, flags):
    """Independent demonstration of the same prefix rule on all three consumers."""
    if op == "cycles":
        cycles = []
        for a, b, step in regions(flags):
            if step == 1:
                cycles.append((a, b, sum(data[2*a + 1:2*b:2])))
            else:
                cycles.extend(zip(range(a, b, step), range(a + 1, b, step),
                                  data[2*a + 1:2*b:2*step]))
        return tuple(cycles)
    if op == "orders":
        words = memoryview(data).cast("Q")
        return b"".join(words[a:b:step].tobytes() for a, b, step in regions(flags))
    result = bytearray(len(data))
    dest = memoryview(result).cast("I")
    src = memoryview(data).cast("I")
    for a, b, step in regions(flags):
        dest[a:b:step] = src[a:b:step]
    return bytes(result)


class SearchLog:
    """Forward calls on the exact flag bytes, counting requests outside public tests."""
    def __init__(self, raw):
        self.raw = raw
        self.finds = self.probes = self.pattern_bytes = self.edge_bytes = 0

    def __len__(self):
        return len(self.raw)

    def __getitem__(self, key):
        return self.raw[key]

    def find(self, *args):
        self.finds += 1
        return self.raw.find(*args)

    def startswith(self, pattern, start):
        self.probes += 1
        self.pattern_bytes += len(pattern)
        return self.raw.startswith(pattern, start)

    def count(self, pattern, start, end):
        self.edge_bytes += end - start
        return self.raw.count(pattern, start, end)

    def totals(self):
        return self.finds, self.probes, self.pattern_bytes, self.edge_bytes


def replay(label, job, target, expected):
    op, data, low, high = job
    flags = live_flags(job)
    before, after = SearchLog(flags), SearchLog(flags)
    if op == "cycles":
        original = target._cycles(data, before)
    else:
        alpha = data[3::4] if op == "clear" else None
        original = target._copy(data, before, alpha, low, high)
    compare((label, "counted original"), op, original, expected)
    compare((label, "counted recovery"), op, recovered(op, data, after), expected)
    print(op, label, before.totals(), after.totals())


def make_job(op, live):
    # Encode both inclusive endpoints and both exclusions. Tag copied records
    # by position so a permutation will be visible in the output.
    width, offset = FIELDS[op]
    data = bytearray((bytes(range(256)) * ((width * len(live) + 255) // 256))
                     [:width * len(live)])
    if op != "cycles":
        data[::width] = bytes(i % 256 for i in range(len(live)))
        data[1::width] = bytes(i // 256 for i in range(len(live)))
    data[offset::width] = bytes(
        (1, 254)[i % 2] if bool(bit) != (op == "clear") else (0, 255)[i % 2]
        for i, bit in enumerate(live))
    return op, bytes(data), 1, 254


def combined(op, left, right, split):
    if op != "cycles":
        return left + right
    right = tuple((a + split, b + split, energy) for a, b, energy in right)
    if left and right and left[-1][1] == split == right[0][0]:
        bridge = left[-1][0], right[0][1], left[-1][2] + right[0][2]
        return left[:-1] + (bridge,) + right[1:]
    return left + right


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Expected the original and improved module paths")
    original = load_module("packed_source", sys.argv[1])
    target = load_module("packed_filter", sys.argv[2])
    saved = []
    jobs = 0
    seams = 0

    def check(label, job, save=False):
        nonlocal jobs
        op, data, _, _ = job
        expected = reference(job)
        replies = (original.direct(job), target.improved(job),
                   recovered(op, data, live_flags(job)))
        for method, answer in zip(("direct", "improved", "recovery"), replies):
            compare((method, op, label), op, answer, expected)
        if save:
            saved.append((label, op, replies, expected))
        jobs += 1
        return replies

    print("Operation, shape, submitted and recovered counts")
    print("Each tuple gives find calls, prefix tests, requested pattern bytes, edge-count bytes")
    for op, (width, field) in FIELDS.items():
        for n in range(10):
            for bits in product((0, 1), repeat=n):
                check(("exhaustive", bits), make_job(op, bits))

        for bounds in ((0, 0), (255, 255), (127, 127), (0, 255), (7, 252)):
            data = bytearray(b"\xff" * (width * 512))
            data[field::width] = bytes(range(256)) * 2
            check(("all values", bounds), (op, bytes(data), *bounds), True)
            check(("empty", bounds), (op, b"", *bounds))

        for changed in range(101):
            pattern = bytearray(i % 3 == 1 for i in range(101))
            pattern[changed] ^= 1
            check(("single flip", changed), make_job(op, pattern))

        for step in (2, 3, 7, 8, 31, 32, 33, 1023, 1024, 1025):
            for delta in (-1, 0, 1):
                split = WINDOW + delta
                bits = bytearray(i >= 5 and (i - 5) % step == 0
                                 for i in range(WINDOW + 79))
                bits[split - 2:split + 2] = b"\x01" * 4
                _, data, low, high = make_job(op, bits)
                key = ("join", step, delta)
                both = check(key, (op, data, low, high), step == 3)
                cut = width * split
                left = check((key, "left"), (op, data[:cut], low, high))
                right = check((key, "right"), (op, data[cut:], low, high))
                for i in range(3):
                    compare((key, i), op, combined(op, left[i], right[i], split), both[i])
                    seams += 1

        stride = {"cycles": 2, "orders": 8, "clear": 32}[op]
        pattern = bytearray(i % stride == 0 for i in range(WINDOW))
        for label in ("clean", "last hit removed"):
            if label != "clean":
                pattern[-stride] = 0
            job = make_job(op, pattern)
            check(label, job, True)
            replay(label, job, target, reference(job))
        shifted = bytearray(i % stride == 0 for i in range(WINDOW * 2 + 7))
        for hit in (5, 13, 21):
            shifted[hit * stride] = 0
        check("repeated damage", make_job(op, shifted), True)

    irregular = make_job("cycles", bytes([1, 0, 1, 0, 0]) * 819)
    check("alternating gaps", irregular, True)
    replay("alternating gaps", irregular, target, reference(irregular))
    for length in (255, 256, 257, 258, 512, 513, 4097):
        for low in (0, 255):
            check(("maximum energy", length, low),
                  ("cycles", b"\xff\xff" * length, low, 255), True)

    for label, op, replies, expected in saved:
        for result in replies:
            compare(("retained", label), op, result, expected)
    print("jobs", jobs, "full replies", 3 * jobs, "split comparisons", seams,
          "retained replies", len(saved) * 3)


if __name__ == "__main__":
    main()
