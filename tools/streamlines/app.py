"""Report byte widths and the widest lines of each successive local file."""

from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from heapq import nlargest
from itertools import compress
from operator import ne
import os
from pathlib import Path
from time import perf_counter_ns

from speedups.ranking import TopK
from speedups.revisions import SnapshotReducer

from .local import read_version


@dataclass(frozen=True, slots=True)
class Version:
    byte_count: int
    rows: int
    nonempty: int
    over_width: int
    widest: tuple[tuple[int, int], ...]  # (one-based row, byte width)


@dataclass(frozen=True, slots=True)
class Times:
    sort: int
    heap: int
    package: int


@dataclass(frozen=True, slots=True)
class Report:
    top: int
    width: int
    versions: tuple[Version, ...]
    input_sha256: str
    scan_calls: int
    scan_bytes: int
    merges: int
    rank_builds: int
    rank_edits: int
    timings_ns: tuple[Times, ...]


@dataclass(slots=True)
class _Work:
    scans: int = 0
    submitted: int = 0
    merges: int = 0
    builds: int = 0
    edits: int = 0


def _scan(limit, work, data):
    if work is not None:
        work.scans += 1
        work.submitted += len(data)
    widths = tuple(map(len, data.split(b"\n")))
    return widths, len(widths) - widths.count(0), sum(w > limit for w in widths)


def _merge(limit, work, left, right):
    if work is not None:
        work.merges += 1
    a, used_a, long_a = left
    b, used_b, long_b = right
    # The last row on the left and first on the right are one physical row.
    x, y = a[-1], b[0]
    widths = a[:-1] + (x + y,) + b[1:]
    used = used_a + used_b - (x > 0 and y > 0)
    long = long_a + long_b + (x + y > limit) - (x > limit) - (y > limit)
    return widths, used, long


def _edits(old, new):
    changes = [(i, new[i]) for i in compress(range(len(new)), map(ne, old, new))]
    changes.extend((i, new[i]) for i in range(len(old), len(new)))
    changes.extend((i, -1) for i in range(len(new), len(old)))
    return tuple(changes)


class _Reader:
    def __init__(self, method, top, width, work=None):
        self.method = method
        self.top = top
        self.width = width
        self.work = work
        self.previous = ()
        self.capacity = 0
        self.raw = None
        if method == "package":
            self.reducer = SnapshotReducer(partial(_scan, width, work),
                                           partial(_merge, width, work))

    def _rank(self, widths):
        n = len(widths)
        if n > self.capacity:
            # Every real row, even an empty one, beats the inactive score -1.
            self.capacity = 1 << (n - 1).bit_length()
            board = widths + (-1,) * (self.capacity - n)
            self.ranking = TopK(board, min(self.top, self.capacity))
            if self.work is not None:
                self.work.builds += 1
            batch = ()
        else:
            batch = _edits(self.previous, widths)
            if self.work is not None:
                self.work.edits += len(batch)
        return self.ranking.apply(batch)[:n]

    def apply(self, data):
        if self.method == "package":
            widths, used, long = self.reducer.apply(data)
        else:
            if self.raw == data:
                return self.last
            self.raw = data
            widths, used, long = _scan(self.width, None, data)
        if self.previous == widths:
            return self.last

        if self.method == "package":
            ids = self._rank(widths)
        elif self.method == "sort":
            ids = sorted(range(len(widths)), key=widths.__getitem__, reverse=True)[:self.top]
        else:
            ids = nlargest(self.top, range(len(widths)), key=widths.__getitem__)
        winners = tuple((i + 1, widths[i]) for i in ids)
        self.previous = widths
        self.last = Version(len(data), len(widths), used, long, winners)
        return self.last


def _reference(data, top, limit):
    # Independent LF scan and pair ordering, with no reuse or padding.
    rows = []
    start = 0
    while (end := data.find(b"\n", start)) >= 0:
        rows.append(end - start)
        start = end + 1
    rows.append(len(data) - start)
    pairs = sorted((-size, i) for i, size in enumerate(rows, 1))[:top]
    return Version(len(data), len(rows), sum(bool(n) for n in rows),
                   len([n for n in rows if n > limit]), tuple((i, -v) for v, i in pairs))


def _pass(paths, method, top, width, work=None):
    digest = sha256()
    reader = _Reader(method, top, width, work)
    results = []
    for i, path in enumerate(paths, 1):
        data = read_version(path)
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
        answer = reader.apply(data)
        if work is not None and answer != _reference(data, top, width):
            raise RuntimeError(f"package disagrees with the reference at version {i}")
        results.append(answer)
    return tuple(results), digest.hexdigest()


_ORDERS = (("sort", "heap", "package"), ("heap", "package", "sort"),
           ("package", "sort", "heap"), ("package", "heap", "sort"),
           ("heap", "sort", "package"), ("sort", "package", "heap"))


def analyze(paths, *, top: int = 5, width: int = 88, repeat: int = 0) -> Report:
    """Read ordered local versions. Optionally repeat three end-to-end methods.

    The first pass checks every answer by an independent scan and full sort.
    Each repeat reads the same paths three more times. Timing includes secure
    opens, reads, fingerprints, summaries, ranking, replies and engine release.
    """
    if not all(type(v) is int for v in (top, width, repeat)):
        raise TypeError("top, width and repeat must be plain integers")
    if top < 1 or width < 0 or repeat < 0:
        raise ValueError("top must be positive, width and repeat nonnegative")
    if isinstance(paths, (str, bytes, os.PathLike)):
        raise TypeError("pass a sequence of file paths, even for one file")
    paths = tuple(map(Path, paths))
    if not paths:
        raise ValueError("provide at least one version")
    work = _Work()
    expected, digest = _pass(paths, "package", top, width, work)
    timings = []
    for r in range(repeat):
        times = {}
        for method in _ORDERS[r % len(_ORDERS)]:
            start = perf_counter_ns()
            actual, observed = _pass(paths, method, top, width)
            elapsed = perf_counter_ns() - start
            if observed != digest:
                raise RuntimeError("input bytes changed between passes")
            if actual != expected:
                raise RuntimeError(f"{method} disagrees with the reference")
            if elapsed <= 0:
                raise RuntimeError("clock resolution too low")
            times[method] = elapsed
            del actual
        timings.append(Times(**times))
    return Report(top, width, expected, digest, work.scans, work.submitted, work.merges,
                  work.builds, work.edits, tuple(timings))
