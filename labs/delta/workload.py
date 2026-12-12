"""Seeded, self-contained versioned document workloads. Python 3.10+.

generate(config) yields JSON-compatible versions. A version contains all
events inherited through parent followed by its own append list. edits(config)
yields an initial bytes snapshot and one revised document per turn. All data
is synthetic. Nothing is read from or written to the host by this module.
"""

from collections import deque
from dataclasses import dataclass
import json
from random import Random
from typing import Iterator


@dataclass(frozen=True, slots=True)
class Config:
    seed: int = 7
    turns: int = 128
    document_bytes: int = 4096
    append_only: bool = False
    branch_rate: float = 0.10
    revisit_rate: float = 0.12
    repeat_rate: float = 0.08
    edit_lines: int = 3
    history_window: int = 64
    max_branches: int = 8
    document: str = "inventory"
    snapshots: bool = True
    edit_sites: int = 1
    site_seed: int | None = None

    def __post_init__(self):
        for key, low in (("seed", None), ("turns", 0), ("document_bytes", 0),
                         ("edit_lines", 1), ("history_window", 2), ("max_branches", 2),
                         ("edit_sites", 1)):
            x = getattr(self, key)
            if type(x) is not int or low is not None and x < low:
                raise ValueError(f"invalid {key}={x!r}")
        for key in ("branch_rate", "revisit_rate", "repeat_rate"):
            x = getattr(self, key)
            if type(x) not in (int, float) or not 0 <= x <= 1:
                raise ValueError(f"{key} must be between 0 and 1")
        if self.site_seed is not None and type(self.site_seed) is not int:
            raise ValueError("site_seed must be an integer or None")
        if not isinstance(self.document, str) or self.document not in _FORMATS:
            raise ValueError("document must be inventory, markdown, or source")
        if type(self.append_only) is not bool or type(self.snapshots) is not bool:
            raise ValueError("append_only and snapshots must be bool")


# Filename, fixed header lines and fixed footer lines.
_FORMATS = {
    "inventory": ("manifest.jsonl", (), ()),
    "markdown": ("stock.md", ("# Stock on hand\n", "\n",
                 "| SKU | Item | Zone | Units | Cents |\n",
                 "| --- | --- | --- | ---: | ---: |\n"), ()),
    "source": ("stock.py", ("# Catalog values in units and cents\n", "STOCK = {\n"), ("}\n",)),
}
_NAMES = ("Café mug", "Linen towel", "Desk lamp", "Tea tin", "Gift box 🎁", "木の匙",
          "Cup 8\"", "Citrus press", "Cafe\u0301 filter", "Crème jug", "Glas – blå",
          "Rope 3/8\"", "Salt & pepper", "Pencil case", "Bol Ø12", "Tea tray")
_ZONES = ("A-01", "B-04", "A-05", "C-02", "B-17", "C-06")


@dataclass(frozen=True, slots=True)
class _Row:
    key: int
    units: int
    cents: int
    zone: str
    line: str


def _row(kind, key, units, cents, zone):
    sku = f"SKU-{key:06d}"
    name = _NAMES[key % len(_NAMES)]
    if kind == "inventory":
        item = {"sku": sku, "name": name, "zone": zone, "units": units,
                "cents": cents, "reorder": units < 20, "hold": None}
        text = json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n"
    elif kind == "markdown":
        text = f"| {sku} | {name} | {zone} | {units} | {cents} |\n"
    else:
        text = f"    {sku!r}: ({name!r}, {zone!r}, {units}, {cents}),\n"
    return _Row(key, units, cents, zone, text)


def _new(kind, key, rng):
    return _row(kind, key, rng.randrange(240), rng.randrange(150, 12500), rng.choice(_ZONES))


@dataclass(frozen=True, slots=True)
class _Document:
    rows: tuple[_Row, ...]
    next_key: int
    target_rows: int

    def text(self, kind):
        _, header, footer = _FORMATS[kind]
        return "".join(header) + "".join(r.line for r in self.rows) + "".join(footer)


def _initial(cfg, rng):
    _, header, footer = _FORMATS[cfg.document]
    size = len("".join(header + footer).encode("utf-8"))
    rows = []
    while size < cfg.document_bytes:
        row = _new(cfg.document, len(rows), rng)
        rows.append(row)
        size += len(row.line.encode("utf-8"))
    return _Document(tuple(rows), len(rows), len(rows))


def _replace(kind, row, action, rng):
    units, zone = row.units, row.zone
    if action == "adjust":
        delta = rng.randint(1, 12)
        units += -delta if units >= delta and rng.randrange(2) else delta
    else:
        zone = _ZONES[(_ZONES.index(zone) + rng.randrange(1, len(_ZONES))) % len(_ZONES)]
    return _row(kind, row.key, units, row.cents, zone)


def _change(cfg, rng, old):
    """One contiguous line splice, with copy-on-write rows for saved versions."""
    kind = cfg.document
    path, header, _ = _FORMATS[kind]
    rows, key, target = old.rows, old.next_key, old.target_rows
    n = len(rows)
    size = rng.randint(1, min(cfg.edit_lines, max(1, target // 8)))
    action = rng.choice(("adjust", "adjust", "adjust", "adjust", "relocate",
                         "append", "append", "insert", "remove", "remove", "reorder"))
    if rng.random() < cfg.repeat_rate:
        action = "unchanged"
    elif not n:
        action = "append"
    elif action in ("append", "insert") and n >= target + max(1, target // 4):
        action = "remove" if n > 1 else "adjust"
    elif action == "remove" and n <= max(1, target * 3 // 4):
        action = "adjust"
    elif action == "reorder" and (n < 2 or cfg.edit_lines < 2):
        action = "adjust"

    put = []
    if action == "unchanged":
        at = take = 0
    elif action in ("append", "insert"):
        at = n if action == "append" else rng.randrange(n)
        take = 0
        put = [_new(kind, key + i, rng) for i in range(size)]
        key += size
    else:
        take = min(n, max(2, size) if action == "reorder" else size)
        at = rng.randrange(n - take + 1)
        changed = rows[at:at + take]
        if action == "reorder":
            put = list(reversed(changed))
        elif action in ("adjust", "relocate"):
            put = [_replace(kind, row, action, rng) for row in changed]
        # A removal inserts no lines.

    new = old if action == "unchanged" else _Document(
        rows[:at] + tuple(put) + rows[at + take:], key, target)
    event = {"type": "document.splice", "path": path, "operation": action,
             "at": len(header) + at, "remove": take, "lines": [r.line for r in put]}
    return new, event


def _sites(cfg):
    seed = cfg.site_seed if cfg.site_seed is not None else cfg.seed ^ 0xF3104
    return Random(seed)


def _revision(cfg, rng, sites, old):
    # For a controlled multi-site trace, divide the rows into bands and
    # make one non-overlapping replacement in each. No offset adjustment
    # is needed, because these splices remove exactly what they insert.
    n = len(old.rows)
    parts = min(cfg.edit_sites, n)
    if parts < 2:
        new, event = _change(cfg, rng, old)
        return new, [event]
    path, header, _ = _FORMATS[cfg.document]
    if rng.random() < cfg.repeat_rate:
        return old, [{"type": "document.splice", "path": path, "operation": "unchanged",
                      "at": len(header), "remove": 0, "lines": []}]
    rows = list(old.rows)
    events = []
    for i in range(parts):
        first, end = n*i // parts, n*(i+1) // parts
        count = sites.randint(1, min(cfg.edit_lines, max(1, (end-first)//8)))
        at = sites.randint(first, end-count)
        action = rng.choice(("adjust", "relocate"))
        put = [_replace(cfg.document, row, action, rng) for row in rows[at:at+count]]
        rows[at:at+count] = put
        events.append({"type": "document.splice", "path": path, "operation": action,
                       "at": len(header) + at, "remove": count, "lines": [r.line for r in put]})
    return _Document(tuple(rows), old.next_key, old.target_rows), events


def edits(config: Config) -> Iterator[bytes]:
    """Initial UTF-8 document, then turns edited snapshots on one line of history."""
    rng = Random(config.seed)
    sites = _sites(config)
    current = _initial(config, rng)
    yield current.text(config.document).encode("utf-8")
    for _ in range(config.turns):
        current, _ = _revision(config, rng, sites, current)
        yield current.text(config.document).encode("utf-8")


@dataclass(frozen=True, slots=True)
class _Version:
    seq: int
    branch: int
    depth: int
    document: _Document


def generate(config: Config) -> Iterator[dict]:
    """Yield exactly turns versions. A parent of -1 means an empty history.

    Branches fork a recent historical version. Revisits resume a previously
    active branch at its saved tip. append_only bypasses both. Each append
    contains only the new events, never the inherited prefix.
    """
    if not config.turns:
        return
    rng = Random(config.seed)
    sites = _sites(config)
    routes = Random(config.seed ^ 0x52C79D13)
    path = _FORMATS[config.document][0]
    recent = deque(maxlen=config.history_window)
    live = {}
    active = None
    next_branch = 1
    for seq in range(config.turns):
        parent = active
        route = "append"
        branch = active.branch if active else 0
        if parent is None:
            route = "root"
            doc = _initial(config, rng)
            events = []
        else:
            if not config.append_only:
                if len(recent) > 1 and routes.random() < config.branch_rate:
                    parent = recent[routes.randrange(len(recent) - 1)]
                    route, branch = "branch", next_branch
                    next_branch += 1
                    if len(live) >= config.max_branches:
                        oldest = min(live, key=lambda key: live[key].seq)
                        del live[oldest]
                elif len(live) > 1 and routes.random() < config.revisit_rate:
                    branch = routes.choice([key for key in live if key != branch])
                    parent = live[branch]
                    route = "revisit"
            doc, events = _revision(config, rng, sites, parent.document)

        if not seq or config.snapshots:
            events.append({"type": "document.snapshot", "path": path,
                           "content": doc.text(config.document)})
        active = _Version(seq, branch, parent.depth + 1 if parent else 1, doc)
        if not config.append_only:
            recent.append(active)
            live[branch] = active
        yield {"seq": seq, "parent": parent.seq if parent else -1, "append": events,
               "metadata": {"route": route, "branch": branch, "depth": active.depth,
                            "records": len(doc.rows)}}
