"""One remembered UTF-8 cut for exact, full category results after byte edits."""
from itertools import combinations_with_replacement, product
from random import Random
from statistics import median
from time import perf_counter_ns
from typing import NamedTuple
from unicodedata import category

from indexed import ScalarIndex
from reuse import Edit
from splice import category_size, replace
from workloads import category_index


def splice(data, start, stop, addition):
    view = memoryview(data)
    return b"".join((view[:start], addition, view[stop:]))


DIGITS = bytes.maketrans(b"123456789", b"000000000")


def labels(data):
    """Fresh line dictionary per call. ASCII digits share category Nd."""
    if len(data) < 128 or data.isascii():
        return category_index(data)
    lines = data.translate(DIGITS).split(b"\n")
    memo = {line: category_index(line) for line in set(lines)}
    return b"Cc".join(map(memo.__getitem__, lines))  # LF is Cc


def unpack(src, edit):
    if not isinstance(edit, Edit) or type(edit.replacement) is not bytes:
        raise TypeError("expected an Edit with a bytes replacement")
    a, b, new = edit.start, edit.stop, edit.replacement
    n = len(src)
    if type(a) is not int or type(b) is not int or not 0 <= a <= b <= n:
        raise ValueError("invalid edit offsets")
    for p in (a, b):
        if p < n and src[p] & 0xC0 == 0x80:
            raise ValueError("edit splits a scalar")
    return a, b, new


class Cursor(NamedTuple):
    source: bytes
    output: bytes
    byte: int
    record: int  # output byte offset, immediately after the last insertion

    @classmethod
    def build(cls, source):
        if type(source) is not bytes:
            raise TypeError("expected UTF-8 bytes")
        return cls(source, labels(source), 0, 0)

    def replace(self, edit):
        src, out, pivot, rank = self
        a, b, new = unpack(src, edit)
        value = labels(new)
        if a == b == pivot:
            left = right = rank
        else:
            left, right = self.cuts(a, b)
        return Cursor(splice(src, a, b, new), splice(out, left, right, value),
                      a + len(new), left + len(value))

    def cuts(self, a, b):
        src, out, pivot, rank = self
        n = len(src)

        def nearest(p):
            x, y = (0, 0) if p <= n // 2 else (n, len(out))
            if abs(p - pivot) < abs(p - x):
                x, y = pivot, rank
            return abs(p - x), x, y

        def locate(p, anchor):
            _, x, y = anchor
            if p < x:
                return y - category_size(src[p:x])
            return y + category_size(src[x:p])

        u = nearest(a)
        if a == b:
            pos = locate(a, u)
            return pos, pos
        # Count the two shortest spans linking both cuts to known ranks.
        v = nearest(b)
        if b - a >= max(u[0], v[0]):
            return locate(a, u), locate(b, v)
        if u[0] <= v[0]:
            left = locate(a, u)
            return left, left + category_size(src[a:b])
        right = locate(b, v)
        return right - category_size(src[a:b]), right


def oracle(text):
    return text.encode(), "".join(category(ch) for ch in text).encode("ascii")


def check_cuts():
    text, offsets = "界Aé😀", (0, 3, 4, 6, 10)
    spans = combinations_with_replacement(range(5), 2)
    for i, (a, b), r in product(range(5), spans, ("", "Z\u0301")):
        old = Cursor(*oracle(text), offsets[i], 2 * i)
        new = old.replace(Edit(offsets[a], offsets[b], r.encode()))
        expected = Cursor(*oracle(text[:a] + r + text[b:]),
                          offsets[a] + len(r.encode()), 2 * (a + len(r)))
        if new != expected:
            raise AssertionError((i, a, b, r))
    for bad in (Edit(1, 1, b""), Edit(0, 10, b"\x80")):
        try:
            Cursor.build(text.encode()).replace(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def history(alternating):
    text = "".join(
        f"[{i:04d}] Café du port • 海辺の駅 — départ {i // 60:02d}:{i % 60:02d}\r\n"
        f"Track {i % 8 + 1} · البوابة {i % 17 + 1} · accessible via lift ♿\r\n\r\n"
        for i in range(360)
    )
    carets = [text.index("[0120]"), text.index("[0240]")]
    notes = (
        "Change at the east exit. Follow the blue signs to quai n° 3. ⚓ Rechecx\bk at 09:15.\r\n",
        "Lift closed for repair. Use the south ramp near Cafe\u0301 Lumière. 迂回路 🚶‍♀️ 08:4x\b5.\r\n",
    )
    actions = [(i, j, ch) for j, note in enumerate(notes) for i, ch in enumerate(note)]
    if alternating:
        actions.sort()  # same two notes, same endpoints, different order
    yield None, *oracle(text)
    for _, j, ch in actions:
        end = carets[j]
        start = end - (ch == "\b")
        addition = "" if ch == "\b" else ch
        a = len(text[:start].encode())
        edit = Edit(a, a + len(text[start:end].encode()), addition.encode())
        text = text[:start] + addition + text[end:]
        carets[j] = start + len(addition)
        if j == 0:
            carets[1] += carets[j] - end
        yield edit, *oracle(text)


def scan(size):
    text = ("Scanning [=" + " " * 100 + "]  active").ljust(size)
    yield None, *oracle(text)
    for a in range(10, 110):
        text = text[:a] + " =" + text[a+2:]
        yield Edit(a, a + 2, b" ="), *oracle(text)


def manifests():
    rng = Random(492)
    size = 0
    for _ in range(10):
        text = "".join(f"Lot {rng.randbytes(12).hex()} · Montréal → 大阪 · {i} cartons\n"
                       for i in range(320))
        src, out = oracle(text)
        yield Edit(0, size, src) if size else None, src, out
        size = len(src)


def trial(method, versions):
    indexed = method in ("index", "refresh")
    worker = category_index if method == "plain" else labels
    elapsed = 0
    for step, (edit, src, expected) in enumerate(versions):
        start = perf_counter_ns()
        if indexed:
            if step == 0:
                state = ScalarIndex.build(src, labels, width=2)
            else:
                state = state.replace(edit)
                if method == "refresh" and step % 16 == 0 and state.pieces > 4 * (
                    (state.size + state.maximum - 1) // state.maximum
                ):
                    state = state.update(state.source(), lookahead=0)
            value = state.join()
        elif method == "cursor":
            state = Cursor.build(src) if not step else state.replace(edit)
            value = state.output
        else:
            if not step:
                state = src, worker(src)
            elif method in ("plain", "direct"):
                old = state[0]
                a, b, new = unpack(old, edit)
                raw = new if a == 0 and b == len(old) else old[:a] + new + old[b:]
                state = raw, worker(raw)
            else:
                state = replace(*state, edit, labels, category_size)
            value = state[1]
        elapsed += perf_counter_ns() - start
        if not step:
            setup = elapsed
        actual = state.source() if indexed else state[0]
        if actual != src or value != expected:
            raise AssertionError((method, step))
    return setup, elapsed - setup, elapsed, state.pieces if indexed else 1


def snapshot_probe():
    """Same ten differing bytes, different positions within an 8 KiB input."""
    def make(changed):
        return b"".join(f"{i:08d}".encode() + ("×é" if i in changed else "é×").encode()
                        + b"A" * 116 for i in range(64))

    old = ScalarIndex.build(make(()), category_index, width=2, maximum=128)
    for blocks in ((0, 16, 32, 48, 63), (0, 1, 2, 4, 63), (0, 1, 2, 3, 63)):
        raw = make(blocks)
        revised = old.update(raw)
        if (revised.source(), revised.join()) != oracle(raw.decode()):
            raise AssertionError(blocks)
        print("snapshot", blocks, revised.processed_bytes, "worker bytes")


def main():
    check_cuts()
    histories = {key: list(history(key == "alternate")) for key in ("local", "alternate")}
    if histories["local"][-1][1:] != histories["alternate"][-1][1:]:
        raise AssertionError("histories differ at the end")
    for n in (128, 2048):
        histories[f"scan-{n}"] = list(scan(n))
    histories["manifests"] = list(manifests())
    methods = ("plain", "direct", "splice", "index", "refresh", "cursor")
    samples = {key: [] for key in product(histories, methods)}
    order = list(samples)
    rng = Random(8701)
    for _ in range(5):
        rng.shuffle(order)
        for key, method in order:
            samples[key, method].append(trial(method, histories[key]))

    print("150 valid cuts and 2 invalid edits checked")
    for key, versions in histories.items():
        print(key, len(versions[0][1]), "initial bytes,", len(versions) - 1, "edits")
        print("method    setup_ms    warm_ms   total_ms   final_pieces")
        for method in methods:
            cold, warm, total, pieces = map(median, zip(*samples[key, method]))
            print(f"{method:8} {cold/1e6:9.3f} {warm/1e6:10.3f} {total/1e6:10.3f} {pieces:9}")


if __name__ == "__main__":
    main()
    snapshot_probe()
