"""Check finite histories, proof boundaries and periodic discovery."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import islice, product
import sys


# Numbers of states and event codes, including reset.
SIZES = {"stock": (13, 7), "wrap": (25, 13), "sensor": (16, 17)}


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def step(kind, s, event):
    if event == 0:
        return 0
    if kind == "stock":
        if event < 4:
            return s + min(event, 12 - s)
        return s - min(event - 3, s)
    if kind == "wrap":
        room = 24 - s
        if s == 0 or event >= room:
            return event
        return s + event + 1
    whole, rem = divmod(s * 3 + event - 1, 4)
    return whole + int(rem >= 2)


def replay(kind, s, data):
    for event in data:
        s = step(kind, s, event)
    return s


def exact(reply, expected):
    return (type(reply) is tuple and len(reply) == len(expected)
            and all(type(x) is int and x == y for x, y in zip(reply, expected)))


def reduced(kind, s, data, fn):
    """Try to isolate a single bad history and shorten it by deletion."""
    def fails(stream):
        try:
            return not exact(fn((kind, ((s, stream),))), (replay(kind, s, stream),))
        except Exception:
            return True
    if not fails(data):
        return "batch dependent"
    width = len(data)
    for _ in range(64):
        if not width:
            break
        for start in range(0, len(data), width):
            trial = data[:start] + data[start + width:]
            if fails(trial):
                data = trial
                break
        else:
            width //= 2
    return s, data


class Audit:
    def __init__(self, original, candidate):
        self.fns = original.direct, candidate.improved
        self.saved = []
        self.counts = dict.fromkeys(SIZES, 0)

    def batch(self, kind, histories, label):
        series = tuple(histories)
        expected = tuple(replay(kind, s, data) for s, data in series)
        for fn in self.fns:
            try:
                answer = fn((kind, series))
            except Exception as exc:
                if len(series) == 1:
                    raise AssertionError((label, kind, fn.__name__, series)) from exc
                if series:
                    for s, data in series:
                        simple = reduced(kind, s, data, fn)
                        if simple != "batch dependent":
                            raise AssertionError((label, kind, fn.__name__, simple)) from exc
                raise AssertionError((label, kind, fn.__name__, "batch error")) from exc
            if not exact(answer, expected):
                for i, (s, data) in enumerate(series):
                    if (type(answer) is not tuple or i >= len(answer)
                            or not exact((answer[i],), (expected[i],))):
                        case = reduced(kind, s, data, fn)
                        raise AssertionError((label, kind, fn.__name__, i, case))
                raise AssertionError((label, kind, fn.__name__, "extra output", answer))
            self.saved.append((answer, expected))
        self.counts[kind] += len(series)
        return expected


def all_starts(kind, streams):
    for data in streams:
        for s in range(SIZES[kind][0] - 1, -1, -1):
            yield s, data


def boundaries(audit):
    for kind, (states, codes) in SIZES.items():
        audit.batch(kind, (), "empty batch")
        audit.batch(kind, all_starts(kind, (b"", b"\0", b"\0\0")), "empty and reset")
        longest = bytes(range(1, codes)) * 7
        audit.batch(kind, ((states - 1, longest), (0, b""), (states - 1, longest)),
                    "duplicate history")

    # All orientations and magnitudes of the last three inverse pairs.
    for size in (64, 65):
        streams = []
        for triple in product(range(1, 7), repeat=3):
            end = bytes(v for x in triple for v in (x, x + 3 if x < 4 else x - 3))
            streams.append(b"\x06" * (size - 64) + b"\x02\x05" * 29 + end)
        audit.batch("stock", all_starts("stock", streams), f"paired {size}")

    for n in (63, 64, 65):
        data = (b"\x05\x02\x03\x06\x04\x01" * 11)[-n:]
        audit.batch("stock", all_starts("stock", (
            data[:i] + b"\0" + data[i+1:] for i in range(n))), f"reset at {n}")

    # Width plus one per word, one extra unit for the missing first space.
    triples = (bytes(widths) for widths in product(range(1, 13), repeat=3)
               if sum(widths) + 3 in (24, 25, 26))
    audit.batch("wrap", all_starts("wrap", triples), "line capacity")
    for n in (15, 16, 17, 31, 32, 33, 63, 64, 65):
        streams = (bytes((code,)) * n for code in range(1, 17))
        audit.batch("sensor", all_starts("sensor", streams), f"rounding at {n}")


def splice_tests(audit):
    # Replacing any prefix by its exact final state preserves the answer.
    for kind, (states, codes) in SIZES.items():
        pairs = []
        for p in (1, 2, 3, 31, 32, 63, 64, 65):
            marker = bytes((codes - 1,))
            block = b"\x01" * (p - 1) + marker
            source = (block * (520 // p + 1))[:519]
            if kind == "wrap":
                source += b"\x07" * 128
            elif kind == "stock":
                source += b"\x01\x02\x06" * 86
            else:
                source += b"\x08" * 64
            for i in (0, 63, 64, 65, 127, 128, 129, 255, 256, 257, 518):
                for correction in (b"\0", b"\x02"):
                    data = source[:i] + correction + source[i+1:]
                    s = (i + p) % states
                    cut = i + 1
                    pairs.extend(((s, data), (replay(kind, s, data[:cut]), data[cut:])))
        out = audit.batch(kind, pairs, "change beside a split")
        assert out[::2] == out[1::2]


def table(kind):
    states, codes = SIZES[kind]
    return tuple(tuple(step(kind, s, e) for s in range(states)) for e in range(codes))


def guard(rows, data, limit=256):
    """Demonstration only. A nonconstant image always means defer."""
    image = tuple(range(len(rows[0])))
    for depth, e in enumerate(islice(reversed(data), limit), 1):
        image = tuple(image[next_state] for next_state in rows[e])
        if image.count(image[0]) == len(image):
            return depth, image[0]
    return None


def fixed_blocks(rows, s, data):
    """Try one verified period and a fixed state. Defer on uncertainty."""
    limit = min(256, len(data) // 4)
    p = data.find(data[:64], 1, 64 + limit)
    if p <= 0 or not data.startswith(memoryview(data)[:-p], p):
        return None
    block = data[:p]
    copies, rest = divmod(len(data), p)
    for used in range(1, min(copies, len(rows[0])) + 1):
        prior = s
        for event in block:
            s = rows[event][s]
        if s == prior or used == copies:
            for event in block[:rest]:
                s = rows[event][s]
            return s, used * p + rest
    return None


class CountRows:
    def __init__(self, rows):
        self.rows = rows
        self.reads = 0

    def __getitem__(self, code):
        self.reads += 1
        return self.rows[code]


def prefix_reads(candidate, kind, data, end):
    # Isolated helper call, using the same events and independently built rows.
    rows = CountRows(table(kind))
    value = candidate._prefix(0, data, end, rows)
    assert exact((value,), (replay(kind, 0, data[:end]),))
    return rows.reads


def missed_proofs(audit, candidate):
    tails = (
        ("stock", b"\x03" * 4 + b"\x01\x04" * 3, 11),
        ("stock", b"\0" + b"\x01\x04" * 3, 0),
        ("sensor", b"\x01" * 3 + b"\x08" * 64, 6),
        ("wrap", b"\x0c" * 2 + b"\x07" * 128, 7),
    )
    for kind, tail, expected in tails:
        rows = table(kind)
        # Verify both the sufficiency of this tail and the need for its first event.
        full = audit.batch(kind, all_starts(kind, (tail,)), "constant suffix")
        less = audit.batch(kind, all_starts(kind, (tail[1:],)), "shorter suffix")
        assert set(full) == {expected} and len(set(less)) > 1
        assert guard(rows, tail[1:]) is None
        block = (b"\x02" * 64 + b"\x05" if kind == "stock" else
                 b"\x07" * 64 + b"\x09")
        for copies in (16, 64):
            data = block * copies + tail
            out = audit.batch(kind, all_starts(kind, (data,)), "irrelevant prefix")
            assert out == full and guard(rows, data) == (len(tail), expected)
            if kind == "stock":
                # Two strided slices and their translated companion.
                print(kind, len(data), "derived slice payload", 3 * (len(data) // 2),
                      "guard depth", len(tail))
            else:
                end = len(data) - (128 if kind == "wrap" else 0)
                reads = prefix_reads(candidate, kind, data, end)
                assert reads == end
                print(kind, len(data), "prefix reads", reads, "guard depth", len(tail))


def period_limit(audit, candidate):
    # Equal total length. Both symbols preserve at least states 7 and 8.
    rows = table("sensor")
    for p in (64, 65):
        block = b"\x07" * (p - 1) + b"\x09"
        data = block * (4160 // p)
        states = audit.batch("sensor", all_starts("sensor", (data,)), f"period {p}")
        assert len(set(states)) > 1 and guard(rows, data) is None
        reads = prefix_reads(candidate, "sensor", data, len(data))
        alternative = fixed_blocks(rows, 0, data)
        assert alternative == (states[-1], 3 * p)
        print("sensor", len(data), "period", p, "prefix reads", reads,
              "verified fixed block steps", alternative[1])
        assert reads == (192 if p == 64 else 4160)
        partial = data + block[:17]
        changed = data[:-1] + b"\x01"
        partial_states = audit.batch("sensor", all_starts("sensor", (partial,)), "partial")
        audit.batch("sensor", all_starts("sensor", (changed,)), "last correction")
        for s in range(16):
            assert fixed_blocks(rows, s, data)[0] == states[-1-s]
            assert fixed_blocks(rows, s, partial)[0] == partial_states[-1-s]
        assert fixed_blocks(rows, 0, changed) is None
    # A repeated width can produce a cycle of length three with no fixed point.
    cycle = b"\x07" * 512
    audit.batch("wrap", all_starts("wrap", (cycle,)), "cycle")
    assert fixed_blocks(table("wrap"), 0, cycle) is None


def main(args):
    if len(args) != 2:
        raise SystemExit("Expected the original and improved Python files")
    original = load("original", args[0])
    candidate = load("candidate", args[1])
    audit = Audit(original, candidate)
    boundaries(audit)
    splice_tests(audit)
    missed_proofs(audit, candidate)
    period_limit(audit, candidate)
    for reply, expected in audit.saved:
        assert exact(reply, expected), "retained answer changed"
    print(audit.counts, sum(audit.counts.values()), "histories",
          len(audit.saved), "retained tuples checked")


if __name__ == "__main__":
    main(sys.argv[1:])
