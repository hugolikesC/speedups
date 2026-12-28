"""Bounded checks for paired thresholds, including the pulse index size limit."""

from bisect import bisect_right
import importlib.util
from itertools import product
from math import isqrt
import sys


def load(name, path):
    # Supply only the two inspected Python modules.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(op, data, a, b):
    if op == "pages":
        advance, words = data
        capacity = max(1, b // advance)
        result = []
        i = 0
        while i < len(words):
            page = []
            while len(page) < capacity and i < len(words):
                remaining = a - words[i]
                i += 1
                while i < len(words) and words[i] <= remaining:
                    remaining -= words[i]
                    i += 1
                page.append(i)
            result.append(tuple(page))
        return tuple(result)
    if op == "jobs":
        result = []
        for i, (cpu, memory) in enumerate(data):
            if cpu > a or memory > b:
                continue
            result.append(i)
            a -= cpu
            b -= memory
        return tuple(result)
    if op != "pulses":
        raise ValueError(op)
    # Alternate two forward searches. The reset sample cannot also fire.
    result = []
    i = 0
    while i < len(data):
        while i < len(data) and data[i] <= b:
            i += 1
        if i == len(data):
            break
        result.append(i)
        i += 1
        while i < len(data) and data[i] > a:
            i += 1
        i += 1
    return tuple(result)


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            exact(a, b) for a, b in zip(actual, expected))
    return actual == expected


def grouped_pulses(data, requests, starts):
    """Test just the proposed index change, retaining the reviewed bit logic."""
    width = (len(data) + 7) // 8
    groups = {}
    for i, value in enumerate(data):
        bits = groups.get(value)
        if bits is None:
            if width * (len(groups) + 1) > (1 << 20):
                raise AssertionError("compact demonstration exceeded its bit budget")
            groups[value] = bits = bytearray(width)
        bits[i >> 3] |= 1 << (i & 7)
    levels = sorted(groups)
    masks = [0]
    for level in levels:
        masks.append(masks[-1] | int.from_bytes(groups.pop(level), "little"))
    odds = (1 << (len(data) & ~1)) // 3 * 2
    decoded, answers = {0: ()}, []
    for reset, trigger in requests:
        low = masks[bisect_right(levels, reset)]
        high = masks[-1] ^ masks[bisect_right(levels, trigger)]
        code = starts(low, high, odds)
        if code not in decoded:
            result = []
            rest = code
            while rest:
                bit = rest & -rest
                result.append(bit.bit_length() - 1)
                rest ^= bit
            if len(decoded) >= 256:
                decoded.clear()
            decoded[code] = tuple(result)
        answers.append(decoded[code])
    return tuple(answers), sum(mask.bit_length() for mask in masks)


class Audit:
    def __init__(self, original, candidate):
        self.original = original
        self.candidate = candidate
        self.saved = None
        self.jobs = self.replies = 0

    def retained(self):
        if self.saved:
            label, expected, outputs = self.saved
            for method, result in outputs:
                if not exact(result, expected):
                    raise AssertionError(("retained answer changed", label, method))

    def run(self, op, data, queries):
        payload = op, data, queries
        expected = tuple(reference(op, data, x, y) for x, y in queries)
        outputs = [("direct", self.original.direct(payload)),
                   ("improved", self.candidate.improved(payload))]
        cost = 0
        if op == "pulses":
            extra, cost = grouped_pulses(data, queries, self.candidate._starts)
            outputs.append(("grouped", extra))
        self.retained()
        for method, answer in outputs:
            if not exact(answer, expected):
                if type(answer) is tuple:
                    for i, (a, b) in enumerate(zip(answer, expected)):
                        if not exact(a, b):
                            raise AssertionError((method, op, data, queries[:i+1], a, b))
                raise AssertionError((method, payload, type(answer), expected))
        self.jobs += 1
        self.replies += len(expected)
        self.saved = ((self.jobs, op), expected, outputs)
        if op == "pulses":
            return outputs[1][1], extra, cost


def enumerations(audit):
    # Reverse alternate rows of the request grid to exercise both directions.
    grid = tuple((a, b) for a in range(5)
                 for b in (range(5) if a % 2 == 0 else reversed(range(5))))
    for length in range(6):
        for samples in product(range(4), repeat=length):
            audit.run("pulses", samples, grid)
    costs = ((0, 0), (0, 1), (1, 0), (1, 1), (0, 2), (2, 0))
    for length in range(4):
        for jobs in product(costs, repeat=length):
            audit.run("jobs", jobs, grid)
    for length in range(5):
        for widths in product((0, 1, 3), repeat=length):
            for advance in (1, 3):
                audit.run("pages", (advance, widths), grid)


def edges(audit):
    limit = (1 << 256) - 1
    over = limit + 1
    settings = tuple(product((0, 1, limit - 1, limit), repeat=2))
    for kind, data in (
        ("pages", (over, (0, 1, limit, 0, over, 0, 1))),
        ("jobs", ((over, 0), (0, over), (0, 0), (1, limit), (limit, 1))),
        ("pulses", (over, limit, limit - 1, 0, 1, limit, 0, over)),
    ):
        audit.run(kind, data, ())
        audit.run(kind, data, settings + settings[::-1])
    # More layouts and distinct start sets than their cache capacities.
    widths = tuple((i, i % 7) for i in range(1, 42))
    audit.run("pages", (1, (1,) * 83), widths + widths[::-1] + widths)
    sweep = tuple((0, i) for i in range(260))
    audit.run("pulses", tuple(range(261)), sweep + sweep[::-1])
    # Disjoint single-resource successes force long joint failures, then
    # varying affordable suffixes and repeated earlier budget pairs.
    costs = tuple((j, 18 - j) for j in range(1, 18)) + ((0, 0),)
    budgets = tuple((j, 17 - j) for j in range(1, 17))
    budgets += tuple(product((1, 8, 18, 29), repeat=2))
    audit.run("jobs", costs, budgets + budgets[::-1])


def separate_tuples(answers):
    # Structural sharing is an observation only. Equality is checked separately.
    seen = []
    for answer in answers:
        if not any(answer is old for old in seen):
            seen.append(answer)
    return len(seen), sum(map(len, seen))


def pulse_limit(audit):
    n = isqrt(1 << 23)
    # Four broad peaks in a quiet, quantized signal. Each arm threshold is
    # reached between peaks. Distinct trigger ranks change the crossing index.
    signal = [(7 * i) % 16 for i in range(n)]
    ramp = [x for x in range(16, 32) for _ in range(3)]
    for offset in (336, 1040, 1744, 2448):
        signal[offset:offset+2*len(ramp)] = ramp + ramp[::-1]
    pairs = tuple(product(range(16), range(15, 31)))
    alternating = (0, 2) * ((n-2)//2) + (1, 0)
    for name, data, requests in (("grid", tuple(signal), pairs),
                                 ("dense", alternating, ((0, 1), (1, 1)) * 16)):
        previous = None
        for current in (data, data + (0,)):
            submitted, grouped, bits = audit.run("pulses", current, requests)
            if previous is not None and not exact(submitted, previous):
                raise AssertionError("a trailing zero changed an emitted index")
            previous = submitted
            levels = sorted(set(current))
            ranks = tuple((bisect_right(levels, a), bisect_right(levels, b))
                          for a, b in requests)
            scans = 1 + sum(a != b for a, b in zip(ranks, ranks[1:]))
            visits = len(current)*scans if len(current) > n else 0
            print(name, "samples", len(current), "levels", len(levels),
                  "settings", len(requests), "rank_pairs", len(set(ranks)),
                  "answers", len(set(submitted)), "fallback_sample_visits", visits,
                  "grouped_significant_bits", bits, "stored_tuples_and_slots",
                  separate_tuples(submitted), "grouped", separate_tuples(grouped))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected original module then improved module")
    audit = Audit(load("original", sys.argv[1]), load("candidate", sys.argv[2]))
    enumerations(audit)
    edges(audit)
    pulse_limit(audit)
    audit.retained()
    print("matched", audit.jobs, "streams and", audit.replies, "ordered replies")


if __name__ == "__main__":
    main()
