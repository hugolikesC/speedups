"""Deterministic finite-domain streams and a reference that visits every request."""
from datetime import date
from hashlib import sha256
from random import Random
from typing import NamedTuple


class Spec(NamedTuple):
    name: str
    task: str
    size: int
    frames: int
    width: int
    pool: int = 0
    edits: str = ""
    k: int = 0

    @property
    def binary(self):
        return self.task in ("fold", "clean", "palette", "levels")

    @property
    def family(self):
        return "bytes" if self.binary else "rank" if self.k else "table"


SEEDS = (72659117, 51790723)
NAMES = tuple(f"band{i}" for i in range(16))
SPECS = (
    Spec("header", "fold", 256, 1, 24),
    Spec("blocks", "fold", 256, 6, 32768),
    Spec("logs", "clean", 256, 12, 4096),
    Spec("tiles", "palette", 256, 4, 2048),
    Spec("fixed", "levels", 256, 10, 16384, edits="hold"),
    Spec("bands", "levels", 256, 14, 4096, edits="one"),
    Spec("sensors", "levels", 256, 10, 32, 16, "all"),
    Spec("calendar", "week", 366, 10, 4096),
    Spec("few-dates", "week", 4096, 12, 24, 8),
    Spec("catalog", "fees", 512, 12, 2048, edits="one"),
    Spec("quotes", "fees", 4096, 14, 64, 16, "all"),
    Spec("search", "fees", 1024, 8, 4096, edits="one", k=16),
    Spec("leader", "fees", 128, 16, 1024, edits="hold", k=1),
    Spec("ticker", "fees", 512, 8, 128, edits="all", k=8),
)
# A 16-color display palette, independent of the input stream.
COLORS = ((0, 0, 0), (128, 0, 0), (0, 128, 0), (128, 128, 0),
          (0, 0, 128), (128, 0, 128), (0, 128, 128), (192, 192, 192),
          (128, 128, 128), (255, 0, 0), (0, 255, 0), (255, 255, 0),
          (0, 0, 255), (255, 0, 255), (0, 255, 255), (255, 255, 255))


def inputs(spec, seed):
    """Tuple of initial fields and ordered (keys, replacement pairs) frames."""
    random = Random(f"{seed}/{spec.name}").random
    fields = {name: i-8 for i, name in enumerate(NAMES)} if spec.edits else {}
    initial = tuple(fields.items())
    offset = int(random()*spec.size)
    frames = []
    for step in range(spec.frames):
        changes = []
        if step and spec.edits in ("one", "all"):
            indices = [step % 16] if spec.edits == "one" else range(16)
            for i in indices:
                name = NAMES[i]
                if spec.edits == "all" or step % 4:
                    fields[name] += 1 if fields[name] < 12 else -24
                changes.append((name, fields[name]))
        if spec.pool:
            ids = ((offset+17*int(random()*spec.pool)) % spec.size for _ in range(spec.width))
        else:
            ids = (int(random()*spec.size) for _ in range(spec.width))
        frames.append((bytes(ids) if spec.binary else tuple(ids), tuple(changes)))
    return initial, tuple(frames)


def palette(x):
    r, g, b = (x >> 5)*255//7, ((x >> 2) & 7)*255//7, (x & 3)*85
    best, distance = 0, 3*256*256
    for i, (red, green, blue) in enumerate(COLORS):
        d = (r-red)**2 + (g-green)**2 + (b-blue)**2
        if d < distance:
            best, distance = i, d
    return best


def fold(x):
    return x + 32 if 65 <= x <= 90 else x


def clean(x):
    return None if (x < 32 and x not in (9, 10)) or x == 127 else x


def level(x, read):
    return x + read(NAMES[x >> 4])


def week(x):
    return tuple(date.fromordinal(730120+x).isocalendar())


def price(x, read):
    return (100+(x*311) % 20000) * (10000+read(NAMES[x % 16]))


STAGES = {
    "fold": (fold,),
    "clean": (fold, clean),
    "palette": (palette,),
    "levels": (level, lambda x: min(255, max(0, x))),
    "week": (week, lambda ywd: 100*ywd[0]+ywd[1] if ywd[2] <= 5 else None),
    "fees": (price, lambda x: (x+5000)//10000, lambda x: (x+2)//5*5),
}


def digest(data):
    return sha256(ascii(data).encode("ascii")).hexdigest()


def reference(spec, payload):
    initial, frames = payload
    first, *rest = STAGES[spec.task]
    state = dict(initial)
    results = []
    for keys, changes in frames:
        state.update(changes)
        row = []
        for x in keys:
            value = first(x, state.__getitem__) if spec.edits else first(x)
            for fn in rest:
                value = fn(value)
            if value is not None and type(value) is not int:
                raise TypeError("expected integer or deletion")
            if not spec.binary or value is not None:
                row.append(value)
        if spec.k:
            row = sorted(range(len(row)), key=lambda j: (-row[j], j))[:spec.k]
        results.append(bytes(row) if spec.binary else tuple(row))
    return tuple(results)
