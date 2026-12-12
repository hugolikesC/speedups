"""Cluster destination reports and per-zone replica plans."""
from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random


def _layout(names):
    indices = sorted(range(len(names)), key=names.__getitem__)
    reorder = None if indices == list(range(len(names))) else itemgetter(*indices)
    labels = tuple(encode_basestring_ascii(names[i]).encode("ascii") for i in indices)
    return labels, reorder


class _Tokens(dict):
    """A small per-writer dictionary for recurring scalar literals."""

    def __missing__(self, value):
        if value is None:
            token = b"null"
        elif type(value) is str:
            token = encode_basestring_ascii(value).encode("ascii")
        else:
            token = str(value).encode("ascii")
        if len(self) < 64:
            self[value] = token
        return token


class _Sections:
    """Keep only the last value tuple and encoded bytes for each section."""

    def __init__(self, labels, reorder):
        self.reorder = reorder
        self.token = _Tokens().__getitem__
        self.sections = []
        for start in range(0, len(labels), 24):
            span = slice(start, start + 24)
            keys = labels[span]
            parts = [b""] * (2 * len(keys))
            parts[::2] = [(b"[[" if i == 0 else b"],[") + key + b","
                          for i, key in enumerate(keys, start)]
            self.sections.append((span, parts))
        self.last = [None] * len(self.sections)
        self.blocks = [b""] * len(self.sections)
        if self.sections:
            self.sections[-1][1].append(b"]]\n")
        self.previous = None
        self.reply = b"[]\n"

    def encode(self, values) -> bytes:
        values = tuple(values)  # A stable snapshot, free of copying for plain tuples.
        if self.previous == values or not self.sections:
            return self.reply
        ordered = self.reorder(values) if self.reorder else values
        for i, (span, parts) in enumerate(self.sections):
            section = ordered[span]
            if section != self.last[i]:
                parts[1::2] = map(self.token, section)
                self.blocks[i] = b"".join(parts)
                self.last[i] = section
        self.previous = values
        self.reply = b"".join(self.blocks)
        return self.reply


class _Digits:
    """Fixed spacing lets a single strided assignment replace all counts."""

    def __init__(self, labels, reorder):
        self.reorder = reorder
        self.labels = labels
        width = len(labels[0]) + 5
        self.fields = slice(width - 2, None, width)
        self.layout = bytearray(b"[[" + b",0],[".join(labels) + b",0]]\n")
        self.table = b"0123456789" + bytes(246)
        self.other = None

    def encode(self, values) -> bytes:
        ordered = self.reorder(values) if self.reorder else values
        try:
            digits = bytes(ordered).translate(self.table)
        except (ValueError, TypeError, OverflowError):
            digits = None
        # Translation sends every non-digit byte to a zero sentinel.
        if digits is None or 0 in digits:
            if self.other is None:
                self.other = _Sections(self.labels, None)
            return self.other.encode(ordered)
        self.layout[self.fields] = digits
        return bytes(self.layout)


def _destinations_writer(names):
    return _Sections(*_layout(names))


def _replicas_writer(names):
    labels, reorder = _layout(names)
    if labels and all(len(key) == len(labels[0]) for key in labels):
        return _Digits(labels, reorder)
    return _Sections(labels, reorder)


def _destinations(draw):
    teams = ("Café", "Jakarta", "Zürich", "Montréal", "Malmö", "大阪",
             "R&D 10%", "São Paulo", "Sydney", "Łódź", "İzmir", "台北")
    services = ("catalog", "billing", "search", "orders", "index", "reports",
                "export", "photos", "feeds", "alerts", "events", "batch")
    names = tuple(sorted(f'{team} \\ "{service}"' for team in teams for service in services))
    hosts = tuple(f"{region} · {pool}" for region in ("Dublin", "東京", "Québec", "Frankfurt")
                  for pool in ("blue", "green"))
    offset = draw(8)
    preferred = [(i + offset) % 8 for i in range(len(names))]
    frames = []
    held = None
    for tick in range(128):
        window, phase = divmod(tick, 16)
        if phase in (1, 5, 9, 13):
            preferred[draw(len(names))] ^= 1  # Handover within the same region.
        if phase in (2, 12):
            held = draw(len(names))
        elif phase in (4, 14):
            held = None
        drained = (window + offset) % 8 if 6 <= phase <= 10 else None
        # Either member of a regional pair can take all its groups.
        frames.append(tuple(None if i == held else hosts[p ^ 1 if p == drained else p]
                            for i, p in enumerate(preferred)))
    return names, frames, _destinations_writer


def _allocate(total, weights, preferred):
    # Largest remainders, resolving ties cyclically from the preferred cluster.
    denominator = sum(weights)
    shares = [total * w // denominator for w in weights]
    order = sorted(range(4), key=lambda i: (-(total * weights[i] % denominator),
                                            (i - preferred) % 4))
    for i in order[:total - sum(shares)]:
        shares[i] += 1
    return shares


def _replicas(draw):
    names = tuple(f'服务 {i:03d} / 集群 "{j:02d}"' for i in range(1, 41) for j in range(1, 5))
    policies = [(3 + draw(6), draw(4)) for _ in range(40)]
    frames = []
    for tick in range(112):
        window, phase = divmod(tick, 16)
        headroom = [2 + draw(6) for _ in range(4)]
        if 6 <= phase <= 10:
            headroom[window % 4] = 0
        plan = []
        for base, preferred in policies:
            demand = base + draw(3) - 1
            weights = headroom.copy()
            weights[preferred] *= 2
            plan.extend(_allocate(demand, weights, preferred))
        frames.append(tuple(plan))
    return names, frames, _replicas_writer


def cases(seed: int) -> dict[str, tuple]:
    random = Random(seed).random

    def draw(n):
        # Use only the reproducible 53-bit random() sequence.
        limit = (1 << 53) - (1 << 53) % n
        while True:
            x = int(random() * (1 << 53))
            if x < limit:
                return x % n

    return {"cluster-handover": _destinations(draw), "replica-rebalance": _replicas(draw)}
