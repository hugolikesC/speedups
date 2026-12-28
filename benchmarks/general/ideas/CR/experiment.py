"""Compile ordered byte ranges into a bulk projection when their shape allows."""

from dataclasses import dataclass


@dataclass
class Counts:
    """Payload lengths and object counts at Python operation boundaries."""
    pairs: int = 0
    parts: int = 0
    views: int = 0
    slots: int = 0
    temporary: int = 0
    output: int = 0

    def joined(self, data, pieces, result, *, views):
        # The accounting examples exclude tiny slices and singleton joins.
        assert len(pieces) >= 2 and all(2 <= len(p) < len(data) for p in pieces)
        self.pairs += len(pieces)
        self.slots += len(pieces)
        if views:
            self.views += 1 + len(pieces)
        else:
            self.parts += len(pieces)
            self.temporary += sum(map(len, pieces))
        self.output += len(result)


def direct(data, spans, counts=None):
    pieces = [data[a:b] for a, b in spans]
    result = b"".join(pieces)
    if counts is not None:
        counts.joined(data, pieces, result, views=False)
    return result


def via_views(data, spans, counts=None):
    root = memoryview(data)
    pieces = [root[a:b] for a, b in spans]
    result = b"".join(pieces)
    if counts is not None:
        counts.joined(data, pieces, result, views=True)
    return result


@dataclass(frozen=True, slots=True)
class Projection:
    mode: str
    inspected: int
    lo: int = 0
    hi: int = 0
    width: int = 0
    step: int = 0
    spans: tuple = ()

    def __call__(self, data, counts=None):
        if self.mode == "direct":
            return direct(data, self.spans, counts)
        if self.mode == "rows":
            shape = ((self.hi - self.lo) // self.width, self.width)
            rows = memoryview(data)[self.lo:self.hi].cast("B", shape)
            result = rows[::self.step].tobytes()
            if counts is not None:
                counts.views += 4  # root, subrange, reshape, row selection
        elif self.mode == "repeat":
            piece = data[self.lo:self.hi]
            result = piece * self.step
            if counts is not None and piece is not data:
                assert len(piece) >= 2
                counts.parts += 1
                counts.temporary += len(piece)
        else:
            result = data[self.lo:self.hi]
        if counts is not None and result is not data:
            assert len(result) >= 2
            counts.output += len(result)
        return result


def prepare(spans):
    """Inspect immutable bounds once. The plan never holds a source buffer."""
    n = len(spans)
    if n < 4:
        return Projection("direct", 0, spans=spans)
    first = delta = None
    runs = 0
    for i, (a, b) in enumerate(spans, 1):
        if a == b:
            continue
        if first is None:
            first = start = a
            runs = 1
        elif a != end:
            # A gap closes the preceding maximal run.
            if delta is None:
                width = end - start
                delta = a - start
                if delta % width:
                    return Projection("direct", i, spans=spans)
            elif end - start != width or a - start != delta:
                return Projection("direct", i, spans=spans)
            start = a
            runs += 1
        end = b

    if first is None:
        return Projection("slice", n)
    if delta is None:
        return Projection("slice", n, first, end)
    if end - start != width:
        return Projection("direct", n, spans=spans)
    if delta == 0:
        return Projection("repeat", n, first, end, step=runs)
    lo, hi = min(first, start), max(first, start) + width
    return Projection("rows", n, lo, hi, width, delta // width)


def examples():
    # One two-byte sensor channel in each eight-byte frame.
    channel = tuple((i + 2, i + 4) for i in range(0, 8192, 8))
    yield "sensor", 8192, channel
    # Reverse scanlines without reversing four-byte pixels or their components.
    yield "raster", 10240, tuple(
        (y + x, y + x + 4)
        for y in reversed(range(0, 10240, 256)) for x in range(0, 256, 4))
    # Copy consecutive variable-width text tokens, excluding the outer padding.
    bounds = [7]
    for i in range(512):
        bounds.append(bounds[-1] + 2 + i % 5)
    yield "editor", bounds[-1] + 7, tuple(zip(bounds, bounds[1:]))
    # Duplicate one fixed-width label in a batch of forms.
    yield "labels", 128, ((12, 28),) * 256
    # Counterexamples: tiny, incompatible pitch, and last field truncated.
    yield "tiny", 32, channel[:2]
    yield "pitch", 8192, tuple((i, i + 3) for i in range(0, 8192, 8))
    yield "late", 8192, channel[:-1] + ((8186, 8189),)


def demonstrate():
    print("case mode K setup strategy pairs parts views slots temp_B output_B")
    for name, size, spans in examples():
        project = prepare(spans)
        metrics = [Counts() for _ in range(3)]
        saved = []
        for j in range(5):
            data = bytes((i * 73 + i // 127 + j * 19) % 256 for i in range(size))
            expected = direct(data, spans, metrics[0])
            other = via_views(data, spans, metrics[1])
            actual = project(data, metrics[2])
            assert type(actual) is bytes and actual == expected == other
            saved.append((actual, expected))
        for label, c in zip(("direct", "views", "plan"), metrics):
            setup = project.inspected if label == "plan" else 0
            print(name, project.mode, len(spans), setup, label, c.pairs,
                  c.parts, c.views, c.slots, c.temporary, c.output)
        del project
        assert all(a == b for a, b in saved)


if __name__ == "__main__":
    demonstrate()
