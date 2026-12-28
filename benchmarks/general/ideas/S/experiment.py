"""Materialize ordered byte planes from shared, changing source records."""

from array import array
from collections import Counter
from random import Random
from struct import Struct
import sys


def _bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


class View:
    """Fixed pages of byte IDs, pure stages, one byte per output lane per ID."""

    def __init__(self, pages, sources, stages, lanes, mode="auto"):
        self.pages, self.lanes = pages, lanes
        self.decode, *self.steps = stages
        self.work = w = Counter()
        p, k = len(pages), len(sources)
        n = sum(map(len, pages))
        self.all = (1 << p) - 1
        sampled = {}
        if mode == "auto":
            if not p or n < k:
                mode = "rows"
            elif p == 1:
                mode = "packed"
            else:
                mode = "indexed"
                for j in (0, p - 1):
                    if len(pages[j]) < k:
                        break
                    sampled[j] = set(pages[j])
                    w["index_reads"] += len(pages[j])
                    if len(sampled[j]) < k:
                        break
                else:
                    mode = "packed"
        self.mode = mode
        if mode == "rows":
            self.sources = list(sources)
            self._rows()
            return

        # The indexed layout only needs the set of pages containing each ID.
        self.sites = None
        if mode == "indexed":
            self.stride = (p + 7) // 8
            self.sites = bytearray(k * self.stride)
            w["index_bytes"] += len(self.sites)
            for page, ids in enumerate(pages):
                if page in sampled:
                    keys = sampled[page]
                else:
                    keys = set(ids)
                    w["index_reads"] += len(ids)
                group, bit = page // 8, 1 << (page % 8)
                for key in keys:
                    self.sites[key * self.stride + group] |= bit
                w["index_bytes"] += len(keys)
                w["mask_ors"] += len(keys)
                w["groups"] += len(keys)
        elif mode == "posted":
            width = max(map(len, pages), default=0)
            code = "B" if width <= 256 else "H" if width <= 65536 else "Q"
            self.sites = [{} for _ in sources]
            for page, ids in enumerate(pages):
                for offset, key in enumerate(ids):
                    offsets = self.sites[key].get(page)
                    if offsets is None:
                        offsets = self.sites[key][page] = array(code)
                        w["groups"] += 1
                    offsets.append(offset)
            w["index_reads"] += n
            w["index_bytes"] += n * array(code).itemsize
        elif mode != "packed":
            raise ValueError(mode)

        self.tables = [bytearray(256) for _ in range(lanes)]
        w["table"] += 256 * lanes
        for key, src in enumerate(sources):
            if not self._where(key):
                continue
            for table, v in zip(self.tables, self._convert(src)):
                table[key] = v
            w["table"] += lanes
        self.tiles = [[None] * p for _ in self.tables]
        self.planes = [()] * lanes
        self.buffers = None
        self._publish([self.all] * lanes)
        if mode == "posted":
            self.buffers = [list(map(bytearray, plane)) for plane in self.planes]
            w["staging"] += n * lanes

    def _where(self, key):
        if self.mode == "packed":
            return self.all
        if self.mode == "posted":
            return self.sites[key]
        start = key * self.stride
        self.work["mask_copy"] += self.stride
        return int.from_bytes(self.sites[start:start + self.stride], "little")

    def _convert(self, src):
        self.work["decodes"] += 1
        self.work["input_bytes"] += len(src)
        self.work["stage_results"] += 1 + len(self.steps)
        row = self.decode(src)
        for step in self.steps:
            row = step(*row)
        return row

    def _rows(self):
        # Fused per row. No intermediate columns between stages.
        columns = [[] for _ in range(self.lanes)]
        for ids in self.pages:
            rows = tuple(self._convert(self.sources[key]) for key in ids)
            for j, col in enumerate(columns):
                col.append(bytes(row[j] for row in rows))
            self.work["output"] += self.lanes * len(ids)
            self.work["pages"] += self.lanes
        self.answer = tuple(map(tuple, columns))
        self.work["refs"] += self.lanes * (1 + len(self.pages))

    def _publish(self, dirty):
        w = self.work
        for lane, bits in enumerate(dirty):
            if not bits:
                continue
            tiles = self.tiles[lane]
            indices = range(len(tiles)) if bits == self.all else _bits(bits)
            for page in indices:
                ids = self.pages[page]
                if self.buffers is None:
                    payload = ids.translate(self.tables[lane])
                    w["translations"] += len(ids)
                else:
                    payload = bytes(self.buffers[lane][page])
                tiles[page] = payload
                w["pages"] += 1
                if payload is not ids:
                    w["output"] += len(payload)
            self.planes[lane] = tuple(tiles)
            w["refs"] += len(tiles)
        self.answer = tuple(self.planes)
        w["refs"] += self.lanes

    def value(self):
        return self.answer

    def apply(self, updates):
        """Atomic replacements of source records, keyed by integer ID."""
        if not updates:
            return self.answer
        if self.mode == "rows":
            for key, src in updates.items():
                self.sources[key] = src
            self._rows()
            return self.answer

        dirty = [0] * self.lanes
        w = self.work
        for key, src in updates.items():
            where = self._where(key)
            if not where:
                continue
            for lane, v in enumerate(self._convert(src)):
                table = self.tables[lane]
                w["compares"] += 1
                if v == table[key]:
                    continue
                table[key] = v
                w["table"] += 1
                if self.mode == "indexed":
                    dirty[lane] |= where
                    w["mask_ors"] += 1
                elif self.mode == "posted":
                    for page, offsets in where.items():
                        buf = self.buffers[lane][page]
                        for pos in offsets:
                            buf[pos] = v
                        dirty[lane] |= 1 << page
                        w["address_reads"] += len(offsets) * offsets.itemsize
                        w["staging"] += len(offsets)
                        w["mask_ors"] += 1
                else:
                    dirty[lane] = self.all
        if any(dirty):
            self._publish(dirty)
        return self.answer


def ink_limit(c, m, y, k):
    total = max(1, c + m + y)
    target = min(total, 450 - k)
    return c * target // total, m * target // total, y * target // total, k


def gain(x):
    return x + x * (255 - x) // 1024


# Three illustrative business rules. Each stage returns one tuple.
INK = (
    lambda text: (int(text, 16),),
    lambda rgb: (rgb >> 16, rgb >> 8 & 255, rgb & 255),
    lambda r, g, b: (255 - r, 255 - g, 255 - b),
    lambda c, m, y: (c, m, y, 3 * min(c, m, y) // 4),
    lambda c, m, y, k: (c - k, m - k, y - k, k),
    lambda c, m, y, k: (gain(c), gain(m), gain(y), k),
    ink_limit,
    lambda c, m, y, k: ((c + 8) // 17, (m + 8) // 17, (y + 8) // 17, (k + 8) // 17),
)

BOX_RECORD = Struct(">4H")
BOX = (
    BOX_RECORD.unpack,
    lambda x, y, z, g: (x + 2, y + 2, z + 2, g + 120),
    lambda x, y, z, g: (*sorted((x, y, z), reverse=True), g),
    lambda x, y, z, g: (x, x + 2 * (y + z), x * y * z, g),
    lambda x, girth, vol, g: (x, girth, (vol + 4999) // 5000, (g + 999) // 1000),
    lambda x, girth, dim, kg: (x, girth, max(dim, kg), int(dim > kg)),
    lambda x, g, kg, d: (kg, 2 if g > 235 else int(x > 80 or g > 180), d),
    lambda kg, size, dim: (min(255, kg), size, min(255, (kg + 19) // 20), dim),
)

SHIFT_RECORD = Struct(">HhHH")
SHIFT = (
    SHIFT_RECORD.unpack,
    lambda start, offset, length, pause: (start + offset, length, min(pause, length)),
    lambda local, length, pause: (local, local + length, pause),
    lambda a, b, p: (a // 15, (b + 14) // 15, (p + 14) // 15),
    lambda a, b, p: (a, b, max(0, b - a - p)),
    lambda a, b, paid: (a % 96, b % 96, paid, int(a // 96 != (b - 1) // 96)),
    lambda a, b, paid, day: (a, b, paid, day, max(0, paid - 32)),
    lambda a, b, paid, day, extra: (a, b, paid, day + 2 * extra),
)


def sample(name, seed, layout="local"):
    rand = Random(seed).random

    def draw(n):
        return int(rand() * n)

    def record():
        if name == "ink":
            return b"%06x" % draw(1 << 24)
        if name == "box":
            return BOX_RECORD.pack(8 + draw(80), 5 + draw(51), 3 + draw(32), 100 + draw(29000))
        return SHIFT_RECORD.pack(draw(1440), 30 * (draw(33) - 16), 180 + draw(541), draw(61))

    def page(j):
        ids = []
        for x in range(128):
            k = (4 * j + draw(16)) % 128
            if name == "box" and x % 8 == 0:
                k = draw(128)
            if name == "shift" and x % 3 == 0:
                k = draw(4)
            ids.append(k)
        if layout == "mixed" or (layout == "outlier" and j in (0, 31)):
            return bytes((j + x) % 128 for x in range(128))
        return bytes(ids)

    stages = {"ink": INK, "box": BOX, "shift": SHIFT}[name]
    sources = tuple(record() for _ in range(128))
    if layout == "tiny":
        return (bytes(range(8)),), sources, stages, []
    changes = []
    for frame in range(24):
        key = (frame // 6) % 4 if name == "shift" and frame % 6 == 0 else draw(128)
        batch = {key: record()}
        if frame % 4 == 1:
            batch[(key + 1) % 128] = record()
        changes.append(batch)
    pages = tuple(page(j) for j in range(32))
    return pages, sources, stages, changes


def trial(inputs, mode):
    pages, raw, steps, edits = inputs
    view = View(pages, raw, steps, 4, mode)
    cold, view.work = view.work, Counter()
    stream = [view.value()]
    stream.extend(view.apply(batch) for batch in edits)
    return stream, view.mode, cold, view.work


def buffer_writes(work):
    """Logical byte writes explicitly attributed to data buffers."""
    return sum(work[k] for k in ("table", "index_bytes", "mask_copy", "staging", "output"))


def demonstrate(details=False):
    columns = ("decodes", "stage_results", "input_bytes", "index_reads", "groups", "mask_ors",
               "compares", "translations", "table", "index_bytes", "mask_copy", "address_reads",
               "staging", "output", "refs", "pages")
    if details:
        print("phase method", *columns)
    else:
        print("method         setup_B    edits_B edit_out_B   decodes   edit_pages")
    for name, layout in (("ink", "local"), ("box", "local"), ("shift", "local"),
                         ("ink", "mixed"), ("ink", "outlier"), ("box", "tiny")):
        inputs = sample(name, 1, layout)
        print(name, layout)
        reference = None
        for mode in ("rows", "packed", "posted", "indexed", "auto"):
            result, used, cold, warm = trial(inputs, mode)
            if reference is None:
                reference = result
            if result != reference:
                raise AssertionError((name, layout, mode))
            label = mode if mode != "auto" else "auto/" + used
            if details:
                for tag, w in (("setup", cold), ("edits", warm)):
                    if w:
                        print(tag, label, *(w[k] for k in columns))
            else:
                print(f"{label:13} {buffer_writes(cold):8} {buffer_writes(warm):10}"
                      f" {warm['output']:10} {cold['decodes'] + warm['decodes']:9}"
                      f" {warm['pages']:12}")


if __name__ == "__main__":
    demonstrate("--details" in sys.argv[1:])
