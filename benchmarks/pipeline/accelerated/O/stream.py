"""Complete JSON reports from a file importer and its sharded queue."""

from json.encoder import encode_basestring_ascii as quote
from operator import itemgetter
from random import Random


def _fields(names, formats):
    # Percent signs in labels are literal even in a percent-format template.
    return ",".join("[" + quote(key).replace("%", "%%") + "," + fmt + "]"
                    for key, fmt in zip(names, formats))


class _Status:
    def __init__(self, names):
        body = _fields(names, ("%d",) * len(names))
        self.pattern = ("[" + body + "]\n").encode("ascii")

    def encode(self, values):
        return self.pattern % values


class _Shards:
    def __init__(self, names):
        formats = ("%d", "%s", "%d", "%s", "%s", "%d", "%s")
        self.layout = []
        for start in range(0, len(names), 7):
            span = slice(start, start + 7)
            prefix = "," if start else "["
            suffix = "]\n" if span.stop == len(names) else ""
            self.layout.append((span, prefix + _fields(names[span], formats) + suffix))
        self.previous = [None] * len(self.layout)
        self.fragments = [b""] * len(self.layout)

    def encode(self, values):
        previous, fragments = self.previous, self.fragments
        for i, (span, pattern) in enumerate(self.layout):
            row = values[span]
            if row == previous[i]:
                continue
            accepted, gauge, rejected, source, state, total, worker = row
            text = pattern % (accepted, quote(gauge), rejected, quote(source),
                              quote(state), total, "null" if worker is None else quote(worker))
            fragments[i] = text.encode("ascii")
            previous[i] = row
        return b"".join(fragments)


class _Reordered:
    """Keep the common sorted-input path free of per-frame permutations."""

    def __init__(self, names, writer):
        self.order = itemgetter(*sorted(range(len(names)), key=names.__getitem__))
        self.emit = writer(self.order(names)).encode

    def encode(self, values):
        return self.emit(self.order(values))


def _status_writer(names):
    return _Status(names) if names == tuple(sorted(names)) else _Reordered(names, _Status)


def _shard_writer(names):
    return _Shards(names) if names == tuple(sorted(names)) else _Reordered(names, _Shards)


def _draw(rng, low, high):
    return low + int((high - low + 1) * rng.random())


def _single_file(rng):
    names = ("accepted_rows", "batch_rows", "bytes_read", "elapsed_ms",
             "processed_rows", "progress_bp", "rejected_rows", "remaining_rows")
    total = _draw(rng, 180_000, 200_000)
    processed = rejected = size = elapsed = 0
    frames = []
    while processed < total:
        batch = min(total - processed, _draw(rng, 1000, 1400))
        processed += batch
        rejected += min(batch, _draw(rng, 0, 6))
        size += batch * _draw(rng, 96, 224)
        elapsed += 8 + batch // _draw(rng, 14, 27)
        frames.append((processed - rejected, batch, size, elapsed, processed,
                       10_000 * processed // total, rejected, total - processed))
    return names, frames, _status_writer


def _shard_queue(rng):
    columns = ("accepted", "gauge", "rejected", "source", "state", "total", "worker")
    regions = ("Brisbane", "Québec", "Osaka", "München", "Lima", "São Paulo", "Perth", "東京")
    count = 32
    names = tuple(f"shard.{i:02d}.{field}" for i in range(count) for field in columns)
    paths = tuple(f"{regions[i // 4]}/part-{i % 4:02d}.csv" for i in range(count))
    totals = [_draw(rng, 12_000, 16_000) for _ in range(count)]
    processed, rejected = [0] * count, [0] * count
    jobs = list(range(4))
    next_job = len(jobs)
    frames = []
    while True:
        owners = {job: f"reader-{i + 1}" for i, job in enumerate(jobs) if job is not None}
        values = []
        for i, total in enumerate(totals):
            progress = 100 * processed[i] // total
            bars = progress // 10
            gauge = "█" * bars + "░" * (10 - bars) + f" {progress}%"
            owner = owners.get(i)
            state = "reading" if owner else ("done" if processed[i] == total else "queued")
            values.extend((processed[i] - rejected[i], gauge, rejected[i], paths[i],
                           state, total, owner))
        frames.append(tuple(values))
        if not owners:
            break
        # Process one work batch per reader. Reassign only after a file finishes.
        for worker, job in enumerate(jobs):
            if job is None:
                continue
            batch = min(totals[job] - processed[job], _draw(rng, 1000, 1500))
            processed[job] += batch
            rejected[job] += min(batch, _draw(rng, 0, 6))
            if processed[job] == totals[job]:
                if next_job < count:
                    jobs[worker] = next_job
                    next_job += 1
                else:
                    jobs[worker] = None
    return names, frames, _shard_writer


def cases(seed: int):
    rng = Random(seed)
    return {"batch-status": _single_file(rng), "shard-queue": _shard_queue(rng)}
