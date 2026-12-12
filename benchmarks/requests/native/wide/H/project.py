"""A review pane over measured line geometry from the public streaming lab."""

from hashlib import sha256
from pathlib import Path
from random import Random


# Relative to labs/streaming at the 8bb179f snapshot. File order defines line IDs.
_FILES = (
    ("sse.py", 370, "0e373f632db40b57692cf789e402871c28080dc056b3f903a05d60e22cfdbb0c"),
    ("lines.py", 233, "bbc28d1049d98fd11cf7fb1ef0259ef4ff44b415d43f6e980733cc87fbdb30a8"),
    ("consumer.py", 226, "36fe8d80ae557f6e8d830eacc5320034c769776442d5afb279f159fe7f363c76"),
    ("latency.py", 232, "c84001fc012978b40fce8cc65b3e007767ebfb25a1012f2b95c21a50c6d0dd6c"),
    ("native.py", 160, "97f1cf1707c58dc34c38c1cc7fe1dc69c46f9123ccd03bd9439417fe57b9bf9c"),
    ("reference.py", 154, "084e2dd154d6312030ea5c3b4085ae3c8214c9d0ea7cf29d3424c24eaa9222b2"),
    ("bench.py", 214, "8b0973d4a8925ff1ee1d05e14ff44a0f14b08da39393c039ceb88216f53b8404"),
    ("bench_lines.py", 195, "7f191968c607e44dee65fed302f11d1dbc34d05a01de4b9e671d3c6c847e6046"),
    ("check.py", 108, "d3c1f4cd21121c5595f9ff8fa078740ee91b6860f170c16e243dc48a574912ff"),
    ("fixtures.py", 113, "cb48c3fb9b399496637f1047009b8c3a83faa0e836c6b358fcb4c59df2237e97"),
    ("test_sse.py", 529, "af9d7fb3b9883b7e26a976f34cfccb75991ea0f841e9198f6227dfad85d93f5f"),
    ("test_lines.py", 209, "2a014d40527e0c4c360fd345e800dddb6c4f7680231be4934a8b94ea8022d251"),
    ("test_latency.py", 107, "6887b74bd36b22a8d9caedab2f531a2ca6b50e28ef643d1ac26389452a789825"),
    ("test_consumer.py", 185, "b97be78734049e96e8a4d492770593ffaf1ab8a2995c7759a8ac7885da29020f"),
    ("test_filters.py", 149, "cbf1ce8fec01b259688b8670ae08946da0d2d50705f7017b8063594df1f3b9cf"),
)


def _layout():
    spans, owners = [], []
    for f, (_, size, _) in enumerate(_FILES):
        spans.append((len(owners), len(owners) + size))
        owners.extend([f] * size)
    return tuple(spans), tuple(owners)


def _source_dir():
    path = Path(__file__).resolve()
    root = path.parents[5]
    # At publication the module is in benchmarks/requests/native/wide/H.
    # An identically deep staging tree can use a sibling speedups checkout.
    if path.parts[-6:-2] != ("benchmarks", "requests", "native", "wide"):
        root = root.parent / "speedups"
    return root / "labs" / "streaming"


def _measure():
    directory = _source_dir()
    widths, indents, enabled = [], [], []
    for name, size, digest in _FILES:
        data = (directory / name).read_bytes()
        if sha256(data).hexdigest() != digest or data.count(b"\n") != size:
            raise ValueError(f"source snapshot mismatch for {name}")
        for line in data.decode("utf-8").split("\n")[:-1]:
            expanded = line.expandtabs(8)
            body = expanded.lstrip(" ")
            widths.append(len(expanded))
            indents.append(len(expanded) - len(body))
            enabled.append(int(bool(body) and not body.startswith("#")))
    return widths, indents, enabled


def _questions(spans, owners):
    n = len(owners)

    def compute(q, read, ask):
        kind, i = divmod(q, n)
        f = owners[i]
        controls = 3 * n + 3 * f
        if kind == 0:  # code rows, hanging continuation indent
            columns = read(controls)
            if columns is None:
                return 1
            remaining = read(i) - columns
            if remaining <= 0:
                return 1
            chunk = columns - min(columns // 2, read(n + i))
            return 1 + (remaining + chunk - 1) // chunk
        if kind == 1:  # unsuppressed excess columns
            if not read(2 * n + i):
                return 0
            return max(0, read(i) - read(controls + 1))
        if kind == 2:  # total height with optional inline warning
            rows = ask(i)
            if read(controls + 2) and ask(n + i):
                rows += 1
            return rows
        # Bottom edge within this file. Remove the lowest set bit of the
        # prefix length, reuse the earlier edge, then add the final run.
        lo = spans[f][0]
        length = i + 1 - lo
        start = lo + (length & (length - 1))
        total = ask(3 * n + start - 1) if start > lo else 0
        for j in range(start, i + 1):
            total += ask(2 * n + j)
        return total

    return compute


def _pages(seed, spans, widths, enabled):
    rng = Random(seed)
    n = len(widths)
    opening, revisit = [], []

    def pick(choices):
        return choices[int(rng.random() * len(choices))]

    def view(lo, hi, focus, inline):
        start = max(lo, min(hi - 24, focus - 8))
        ids = [3 * n + hi - 1]  # scrollbar extent
        for i in range(start, start + 24):
            ids.extend((3 * n + i, i))
            if inline:
                ids.append(n + i)
        ids.extend((2 * n + focus, 3 * n + focus))  # active selection
        return tuple(ids)

    for f, (lo, hi) in enumerate(spans):
        base = 3 * n + 3 * f
        long_lines = [i for i in range(lo, hi) if enabled[i] and widths[i] > 80]
        focus = pick(long_lines)
        opening.append(({}, view(lo, hi, focus, True)))
        opening.append(({2 * n + focus: 0}, view(lo, hi, focus, True)))
        # Switch to a side pane and hide warnings.
        columns = pick((None, 44, 52, 60, 68))
        opening.append(({base: columns, base + 2: 0}, view(lo, hi, pick(long_lines), False)))

        # On a second tour, change the rule and restore the exemption list
        # while annotations are still hidden. Some tabs update in background.
        limit = pick((72, 76, 79, 84))
        targets = [i for i in range(lo, hi) if enabled[i] and widths[i] > limit]
        selected = pick(targets)
        hidden = view(lo, hi, selected, False) if f % 3 else ()
        revisit.append(({base + 1: limit, 2 * n + focus: 1}, hidden))
        revisit.append(({base + 2: 1}, view(lo, hi, selected, True)))
        dismiss = {2 * n + i: 0 for i in targets if abs(i - selected) <= 4}
        revisit.append((dismiss, view(lo, hi, selected, True)))
    return opening + revisit


def cases(seed):
    spans, owners = _layout()
    widths, indents, enabled = _measure()
    initial = tuple(widths + indents + enabled + [72, 80, 1] * len(spans))
    frames = _pages(seed, spans, widths, enabled)
    return {"source-review-pane": (initial, 4 * len(owners), _questions(spans, owners), frames)}


class _Pane:
    """Direct layout. Prefix sums for text and reverse bitsets for warnings."""

    def __init__(self, initial, count):
        self.spans, self.owner = _layout()
        self.n = count // 4
        self.x = list(initial)
        self.rows = [0] * self.n
        self.ends = [0] * self.n
        self.ready = [False] * len(self.spans)
        self.masks = [None] * len(self.spans)

    def _edit(self, edits):
        x, n = self.x, self.n
        for k, value in edits.items():
            if x[k] == value:
                continue
            x[k] = value
            if k >= 3 * n:
                f, option = divmod(k - 3 * n, 3)
                if option == 0:
                    self.ready[f] = False
                elif option == 1:
                    self.masks[f] = None
                continue
            kind, i = divmod(k, n)
            f = self.owner[i]
            if kind != 2:
                self.ready[f] = False
            if kind == 0:
                self.masks[f] = None
            elif kind == 2 and self.masks[f] is not None and x[i] > x[3 * n + 3 * f + 1]:
                # The binary eligibility flag changed on an over-limit line.
                self.masks[f] ^= 1 << (self.spans[f][1] - 1 - i)

    def _wrap(self, f, width):
        x, n = self.x, self.n
        lo, hi = self.spans[f]
        total = 0
        for i in range(lo, hi):
            rows = 1
            if width is not None and x[i] > width:
                available = max(width - x[n + i], (width + 1) // 2)
                rows = 2 + (x[i] - width - 1) // available
            total += rows
            self.rows[i] = rows
            self.ends[i] = total
        self.ready[f] = True

    def _warnings(self, f, limit):
        x, n = self.x, self.n
        lo, hi = self.spans[f]
        mask = 0
        for i in range(lo, hi):
            if x[i] > limit and x[2 * n + i]:
                mask |= 1 << (hi - 1 - i)
        self.masks[f] = mask
        return mask

    def apply(self, edits, requests):
        self._edit(edits)
        x, n = self.x, self.n
        result = []
        for q in requests:
            kind, i = divmod(q, n)
            f = self.owner[i]
            base = 3 * n + 3 * f
            if kind == 1:
                extra = x[i] - x[base + 1]
                result.append(extra if extra > 0 and x[2 * n + i] else 0)
                continue
            if not self.ready[f]:
                self._wrap(f, x[base])
            if kind == 0:
                answer = self.rows[i]
            elif kind == 2:
                answer = self.rows[i]
                if x[base + 2] and x[2 * n + i] and x[i] > x[base + 1]:
                    answer += 1
            else:
                answer = self.ends[i]
                if x[base + 2]:
                    mask = self.masks[f]
                    if mask is None:
                        mask = self._warnings(f, x[base + 1])
                    answer += (mask >> (self.spans[f][1] - 1 - i)).bit_count()
            result.append(answer)
        return tuple(result)


def special(initial, count, compute):
    """Use the known pane schema. Never call or inspect the query function."""
    return _Pane(initial, count)
