"""Differential tests for historical reads, with independent workload pairs."""

import importlib.util
from itertools import product
import sys


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _change(kind, state, arg):
    if kind == "garage":
        capacity, used, lost = state
        if arg < 0:
            return capacity, used - min(used, -arg), lost
        admitted = min(capacity - used, arg)
        return capacity, used + admitted, lost + (arg - admitted)
    if kind == "tile":
        offset, pixels = arg
        data = bytearray(state)
        for j, pixel in enumerate(pixels, offset):
            data[j] = pixel
        return bytes(data)
    if kind == "menu":
        return tuple(dict.fromkeys((arg,) + state))[:6]
    raise ValueError(kind)


def _reference(job):
    kind, rows, reads = job
    default = {"tile": bytes(64), "garage": (50, 0, 0), "menu": ()}[kind]
    wanted = {cut for cut, _ in reads}
    snapshots = {0: {}}
    states = {}
    for cut, (key, reset, value) in enumerate(rows, 1):
        if reset:
            states[key] = value
        else:
            states[key] = _change(kind, states.get(key, default), value)
        if cut in wanted:
            snapshots[cut] = states.copy()
    return tuple(snapshots[cut].get(key, default) for cut, key in reads)


def _same(got, want, tag):
    if type(got) is not type(want):
        raise AssertionError((tag, type(got), type(want)))
    if type(want) is tuple:
        if len(got) != len(want):
            raise AssertionError((tag, len(got), len(want)))
        for i, (a, b) in enumerate(zip(got, want)):
            _same(a, b, (tag, i))
    elif got != want:
        raise AssertionError((tag, got, want))


class _Audit:
    def __init__(self, direct, improved):
        self.methods = (direct, improved)
        self.saved = []
        self.jobs = self.answers = 0

    def run(self, tag, job):
        expected = _reference(job)
        for method in self.methods:
            got = method(job)
            label = (tag, method.__name__)
            _same(got, expected, label)
            self.saved.append((got, expected, label))
        self.jobs += 1
        self.answers += len(expected)
        return expected

    def visits(self, tag, job):
        # The ordinary tuple job is tested first. Only this second execution
        # counts indexed row fetches. It supplies the same records in order.
        expected = self.run(tag, job)
        kind, rows, reads = job
        counts = []

        class Metered(tuple):
            def __getitem__(self, i):
                hits[i] += 1
                return super().__getitem__(i)

            def __iter__(self):
                for i in range(len(self)):
                    yield self[i]

        for method in self.methods:
            hits = [0] * len(rows)
            got = method((kind, Metered(rows), reads))
            _same(got, expected, (tag, method.__name__, "metered"))
            self.saved.append((got, expected, tag))
            counts.append(sum(hits))
        print(tag, "row fetches, direct and improved", *counts)
        return expected, tuple(counts)

    def finish(self):
        for got, expected, label in self.saved:
            _same(got, expected, ("retained", label))
        print(self.jobs, "ordinary tuple jobs,", self.answers,
              "read answers per method,", len(self.saved), "retained replies checked")


def _zeros(audit):
    # Drop each zero and remap cuts, including pairs of distinct cuts that
    # collapse to the same cut. Compare every prefix, in neither time order.
    for capacity, used in ((0, 0), (2, 1)):
        for changes in product((-1, 0, 1), repeat=6):
            rows = ((9, True, (capacity, used, 5)),) + tuple(
                (9, False, change) for change in changes)
            reads = tuple((cut, 9) for cut in (7, 3, 0, 5, 2, 3, 6, 1, 4)) + ((6, -1),)
            kept = []
            remap = [0]
            for row in rows:
                if row[1] or row[2]:
                    kept.append(row)
                remap.append(len(kept))
            new_reads = tuple((remap[cut], key) for cut, key in reads)
            tag = (capacity, changes)
            a = audit.run((tag, "full"), ("garage", rows, reads))
            b = audit.run((tag, "trimmed"), ("garage", tuple(kept), new_reads))
            _same(a, b, tag)


def _cliff(audit):
    size = 4096
    key = 7
    rows = (((key, True, (80, 70, 13)),)
            + ((2, False, 1),) * (size - 69)
            + ((key, False, -1), (key, False, 0)) * 34)
    reads = ((size, key),)
    a, first = audit.visits("idle reports", ("garage", rows, reads))
    _same(a, ((80, 36, 13),), "known result")
    # Moving an idle report to a different garage is an identity on the
    # complete state, including the garage receiving that idle report.
    other = rows[:-3] + ((2, False, 0),) + rows[-2:]
    b, second = audit.visits("one idle report moved", ("garage", other, reads))
    c, third = audit.visits("one duplicate read", ("garage", rows, reads * 2))
    _same(b, a, "moved identity")
    _same(c, a * 2, "duplicate read")
    print("extra row fetches from that single placement", first[1] - second[1],
          "and after duplicating the read", third[1] - second[1])


def _bridges(audit):
    # The oldest saved change is just before, at, or after a queued cut.
    # Include cuts at zero, ties on two slots and reads before assignments.
    q = 9
    budget = 4*q + 64
    for left in (0, 1, budget - 1, budget, budget + 1, 2*budget + 7):
        for extra in (-1, 0, 1):
            for reset_a, reset_b in product((False, True), repeat=2):
                prefix = [(i % 2, False, (i % 7) - 2) for i in range(left)]
                if reset_a and left >= 1:
                    prefix[left // 2] = (0, True, (13, 10, 37))
                if reset_b and left >= 2:
                    prefix[left - 1] = (1, True, (8, 5, 21))
                tail = tuple((0, False, 17 if i % 2 else -3)
                             for i in range(budget + extra))
                rows = tuple(prefix) + tail
                n = len(rows)
                reads = ((n, 0), (left, 1), (0, 0), (left, 0), (n, 0),
                         (left // 2, 0), (left, 1), (max(0, left - 1), 1),
                         (left // 2, 42))
                tag = ("bridge", left, extra, reset_a, reset_b)
                audit.run(tag, ("garage", rows, reads))


def _coverage(audit, kind):
    # Change only the old base, then remove exactly one unit of information
    # from the common suffix. The first requested cut is tied and nonfinal.
    key = -4
    if kind == "tile":
        bases = (bytes([12]) * 64, bytes([27]) * 64)
        tail = []
        for line in range(8):
            tail.extend(((line * 8, b"abcde"), (line * 8 + 3, b"12345")))
        incomplete = [(1, b"bcde")] + tail[1:]
        final = (0, b"Z")
    else:
        bases = ((80,), (91,))
        tail = [10, 11, 12, 13, 14, 11, 13, 15]
        incomplete = [11] + tail[1:]
        final = 16
    answers = []
    for edits in (tail, incomplete):
        for base in bases:
            prefix = ((key, True, base),) + ((11, False, final),) * 255
            rows = prefix + tuple((key, False, arg) for arg in edits + [final])
            n = len(rows)
            reads = ((n, key), (n-1, key), (n-1, key), (n, key))
            tag = (kind, "full" if edits is tail else "hole", len(answers))
            reply, _ = audit.visits(tag, (kind, rows, reads))
            answers.append(reply)
    _same(answers[0], answers[1], (kind, "erased base"))
    if answers[2][1] == answers[3][1] or answers[2][0] != answers[3][0]:
        raise AssertionError((kind, "the earlier cut alone should see the old base"))


def _width_cost(audit):
    # Project operand widths for pure departures. The guarded fold below
    # is an independent calculation, never substituted into either module.
    changes = (-1,) * 255 + (-(1 << 65535),)
    rows = tuple((3, False, delta) for delta in changes)
    result = audit.run("wide departure", ("garage", rows, ((len(rows), 3),)))
    _same(result, ((50, 0, 0),), "wide departure")
    costs = []
    for policy in ("forward", "merged", "guarded"):
        parts = []
        bits = 0
        for value in reversed(changes):
            merge = parts and policy != "forward"
            if merge and policy == "guarded":
                merge = parts[-1].bit_length() <= max(64, 2 * value.bit_length())
            if merge:
                bits += max(parts[-1].bit_length(), value.bit_length())
                parts[-1] += value
            else:
                parts.append(value)
        used = 0
        for part in reversed(parts):
            bits += max(used.bit_length(), part.bit_length())
            used = max(0, used + part)
        _same(used, result[0][1], policy)
        costs.append(bits)
    print("projected total addition widths, forward, merged and guarded", *costs)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected paths to the original and improved modules")
    original = _load("original", sys.argv[1])
    candidate = _load("candidate", sys.argv[2])
    audit = _Audit(original.direct, candidate.improved)
    for kind in ("garage", "tile", "menu"):
        audit.run((kind, "empty"), (kind, (), ()))
        audit.run((kind, "initial"), (kind, (), ((0, 0), (0, -1), (0, 0))))
    _zeros(audit)
    _cliff(audit)
    _bridges(audit)
    _coverage(audit, "tile")
    _coverage(audit, "menu")
    _width_cost(audit)
    audit.finish()


if __name__ == "__main__":
    main()
