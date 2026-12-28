"""Evaluate every request in a queued sequence of immutable pipeline snapshots."""

from collections import Counter
from itertools import islice, repeat
from textwrap import wrap


class Pipeline:
    """Source slots come first. add returns the index of a new derived slot."""

    def __init__(self, initial):
        self.initial = tuple(initial)
        self.stages = []

    def add(self, function, *inputs):
        self.stages.append((function, inputs))
        return len(self.initial) + len(self.stages) - 1


def _direct(graph, observe, requests, c, snapshots=False):
    """Rebuild on changes, optionally caching by the entire input snapshot."""
    n = len(graph.initial)
    values = list(graph.initial) + [None] * len(graph.stages)
    c["value_slots"] = len(values)
    rows, cache = [], {}
    c["request_reads"] += len(requests)
    for patch in requests:
        changed = not rows
        for source, value in patch.items():
            c["patch_items"] += 1
            c["source_tests"] += 1
            if values[source] != value:
                values[source] = value
                changed = True
        if changed and snapshots:
            key = tuple(islice(values, n))
            c["snapshot_reads"] += 1
            c["snapshot_key_cells"] += n
            row = cache.get(key)
            changed = row is None
        if changed:
            for slot, (fn, inputs) in enumerate(graph.stages, n):
                values[slot] = fn(*(values[j] for j in inputs))
                c["arg_reads"] += len(inputs)
            c["visits"] += len(graph.stages)
            c["calls"] += len(graph.stages)
            row = tuple(values[j] for j in observe)
            c["output_fields"] += len(observe)
            if snapshots:
                cache[key] = row
                c["snapshot_writes"] += 1
        rows.append(row)
    return rows


def _online(graph, observe, requests, c, memo):
    """Topological dirty propagation with equality cutoff and optional full memo."""
    n = len(graph.initial)
    values = list(graph.initial) + [None] * len(graph.stages)
    c["value_slots"] = len(values)
    fanout = [0] * len(values)
    watched = set(observe)
    for i, (_, inputs) in enumerate(graph.stages):
        for j in inputs:
            fanout[j] |= 1 << i
            c["index_edges"] += 1
    c["fanout_bits"] = sum(mask.bit_length() for mask in fanout)
    caches = [{} for _ in graph.stages] if memo else None
    missing = object()
    rows = []
    c["request_reads"] += len(requests)
    for t, patch in enumerate(requests):
        pending = 0 if t else (1 << len(graph.stages)) - 1
        emit = not t
        for source, value in patch.items():
            c["patch_items"] += 1
            c["source_tests"] += 1
            if values[source] != value:
                values[source] = value
                if t:
                    pending |= fanout[source]
                    emit |= source in watched
                    c["mask_unions"] += 1
        while pending:
            # Each arc goes to a higher slot. No stage runs twice in one row.
            c["pending_bits"] += pending.bit_length()
            i = (pending & -pending).bit_length() - 1
            pending &= pending - 1
            fn, inputs = graph.stages[i]
            args = tuple(values[j] for j in inputs)
            c["visits"] += 1
            c["arg_reads"] += len(inputs)
            result = missing
            if memo:
                result = caches[i].get(args, missing)
                c["memo_reads"] += 1
            if result is missing:
                result = fn(*args)
                c["calls"] += 1
                if memo:
                    caches[i][args] = result
                    c["memo_writes"] += 1
                    c["memo_cells"] += len(args) + 1
            slot = n + i
            if t:
                c["cutoff_tests"] += 1
                if values[slot] == result:
                    continue
                pending |= fanout[slot]
                emit |= slot in watched
                c["mask_unions"] += 1
            values[slot] = result
        if emit:
            row = tuple(values[j] for j in observe)
            c["output_fields"] += len(observe)
        rows.append(row)
    return rows


class _Batch:
    """Each column stores (class at every effective request, actual class values)."""

    def __init__(self, counts, share=True):
        self.c = counts
        self.share = share
        self.ids = {}
        self.codes = [()]  # Schedule zero broadcasts a constant.
        self.joins = {}
        self.folds = {}

    def encode(self, series):
        # Hash a new schedule here, then use a small handle on every edge.
        code = self.pack(series)
        self.c["intern_probes"] += 1
        label = self.ids.setdefault(code, len(self.codes))
        if label == len(self.codes):
            self.codes.append(code)
            self.c["stored_codes"] += self.width
        return label

    def sources(self, initial, requests, guard):
        self.c["request_reads"] += len(requests)
        histories = [[(0, x)] for x in initial]
        self.stops = []
        for t, patch in enumerate(requests):
            changed = False
            for i, value in patch.items():
                self.c["patch_items"] += 1
                h = histories[i]
                if not t:
                    h[0] = (0, value)
                else:
                    self.c["source_tests"] += 1
                    if h[-1][1] == value:
                        continue
                    if not changed:
                        self.stops.append(t)
                        changed = True
                    h.append((len(self.stops), value))
        self.stops.append(len(requests))
        self.width = len(self.stops)
        self.pack = bytes if self.width <= 256 else tuple
        self.c["epochs"] = self.width

        for j, h in enumerate(histories):
            self.c["source_runs"] += len(h)
            if len(h) == 1:
                histories[j] = (), (h[0][1],)
                continue
            labels = {}
            runs = [(t, labels.setdefault(v, len(labels))) for t, v in h]
            self.c["source_labels"] += len(h)
            self.c["returns"] += len(h) - len(labels)
            histories[j] = runs, tuple(labels)
        self.c["source_values"] = sum(len(v) for _, v in histories)
        if guard and not self.c["returns"]:
            return None

        columns = []
        for runs, values in histories:
            self.c["value_slots"] += len(values)
            schedule = 0
            if runs:
                dense = []
                for i, (t, k) in enumerate(runs):
                    end = runs[i + 1][0] if i + 1 < len(runs) else self.width
                    dense.extend(repeat(k, end - t))
                schedule = self.encode(dense)
                self.c["source_codes"] += self.width
            columns.append((schedule, values))
        return columns

    def align(self, parents):
        """Reuse a join across stages even when all their data values differ."""
        c = self.c
        c["plan_edges"] += len(parents)
        # Permuting, repeating or adding constant arguments does not change
        # which requests have equal argument tuples.
        shapes = frozenset(p for p, _ in parents if p)
        found = None
        if self.share:
            c["join_probes"] += 1
            c["join_key_cells"] += len(shapes)
            found = self.joins.get(shapes)
        if found is None:
            axes = {p: i for i, p in enumerate(shapes, 1)}
            if not shapes:
                schedule, bindings = 0, ((0,),)
            elif len(shapes) == 1:
                schedule = next(iter(shapes))
                j = next(i for i, (p, _) in enumerate(parents) if p)
                bindings = tuple((0, i) for i in range(len(parents[j][1])))
                c["unary_selects"] += j + 1
            else:
                # Transpose aligned codes, never enumerate a Cartesian product.
                joint = {}
                rows = zip(*(self.codes[p] for p in axes))
                schedule = self.encode(joint.setdefault(key, len(joint)) for key in rows)
                bindings = tuple((0, *key) for key in joint)
                c["joint_labels"] += self.width
                c["joint_key_cells"] += self.width * len(shapes)
                c["joint_codes"] += self.width
            c["join_builds"] += 1
            c["binding_cells"] += (1 + len(shapes)) * len(bindings)
            found = schedule, bindings, axes
            if self.share:
                c["join_writes"] += 1
                c["stored_join_axes"] += len(shapes)
                self.joins[shapes] = found
        schedule, bindings, axes = found
        pick = tuple(axes.get(p, 0) for p, _ in parents)
        return schedule, bindings, pick

    def apply(self, fn, columns, inputs):
        c = self.c
        c["visits"] += 1
        parents = tuple(columns[j] for j in inputs)
        schedule, bindings, pick = self.align(parents)
        c["calls"] += len(bindings)
        c["arg_reads"] += len(bindings) * len(inputs)
        if len(bindings) == 1:
            c["value_slots"] += 1
            return 0, (fn(*(values[0] for _, values in parents)),)
        labels, ids = {}, []
        for binding in bindings:
            value = fn(*(values[binding[k]] for (_, values), k in zip(parents, pick)))
            ids.append(labels.setdefault(value, len(labels)))
        c["result_labels"] += len(ids)
        c["value_slots"] += len(labels)
        if len(labels) == 1:
            schedule = 0
        elif len(labels) != len(ids):
            # Combine classes only when different bindings produced equal values.
            projected = None
            if self.share:
                key = schedule, tuple(ids)
                c["fold_probes"] += 1
                c["fold_key_cells"] += len(ids)
                projected = self.folds.get(key)
            if projected is None:
                c["fold_codes"] += self.width
                mapped = map(ids.__getitem__, self.codes[schedule])
                projected = self.encode(mapped)
                if self.share:
                    c["fold_writes"] += 1
                    c["stored_fold_ids"] += len(ids)
                    self.folds[key] = projected
            schedule = projected
        return schedule, tuple(labels)

    def emit(self, columns, observe):
        # No later stage consumes these tuples. Decode directly without
        # building another joint table just to replay the observations.
        streams = []
        for j in observe:
            schedule, values = columns[j]
            streams.append(map(values.__getitem__, self.codes[schedule]) if schedule
                           else repeat(values[0], self.width))
        pages = zip(*streams) if streams else repeat((), self.width)
        self.c["output_fields"] += len(observe) * self.width
        rows = []
        for stop, page in zip(self.stops, pages):
            rows.extend(repeat(page, stop - len(rows)))
        return rows


def run(graph, observe, requests, mode="batch"):
    """Return all ordered rows and deterministic operation counts for one queue."""
    c = Counter(output_refs=len(requests))
    if not requests:
        return [], c
    if mode in ("direct", "snapshot") or (mode == "auto" and len(requests) == 1):
        return _direct(graph, observe, requests, c, mode == "snapshot"), c
    if mode in ("dirty", "memo"):
        return _online(graph, observe, requests, c, mode == "memo"), c
    if mode not in ("replan", "batch", "auto"):
        raise ValueError(mode)
    batch = _Batch(c, share=mode != "replan")
    columns = batch.sources(graph.initial, requests, mode == "auto")
    if columns is None:
        # No input ever revisited a prior value. Charge the failed prepass.
        c["declined"] = 1
        del batch, columns
        if c["epochs"] == 1:
            return _direct(graph, observe, requests[:1], c) * len(requests), c
        return _online(graph, observe, requests, c, False), c
    for fn, inputs in graph.stages:
        columns.append(batch.apply(fn, columns, inputs))
    return batch.emit(columns, observe), c


def _sum(*numbers):
    return sum(numbers)


def invoice():
    """Promotion and destination changes with independent basket edits."""
    quantities = tuple(1 + i % 5 for i in range(24))
    g = Pipeline((0, 5) + quantities)
    totals, taxes, labels = [], [], []
    for i in range(len(quantities)):
        price = 99 + 37 * i
        gross = g.add(lambda q, p=price: p * q, i + 2)
        net = g.add(lambda x, off: (x * (100 - off) + 50) // 100, gross, 0)
        tax = g.add(lambda x, rate: (x * rate + 50) // 100, net, 1)
        due = g.add(lambda x, y: x + y, net, tax)
        labels.append(g.add(lambda x: f"{x // 100}.{x % 100:02d}", due))
        taxes.append(tax)
        totals.append(due)
    observe = (g.add(_sum, *totals), g.add(_sum, *taxes), *labels)
    patches = [{} for _ in range(144)]
    for t, p in enumerate(patches):
        if t and t % 3 == 0:
            p[0] = (0, 10, 15, 10)[(t // 3) % 4]
        if t and t % 5 == 0:
            p[1] = (5, 8, 0, 8)[(t // 5) % 4]
        if t and t % 13 == 0:
            i = (7 * (t // 13)) % len(quantities)
            p[i + 2] = quantities[i] + 1
    return g, observe, patches


def _wrap(text, width):
    return tuple(wrap(text, width=width))


def pages():
    """Live print preview with wrapping, vertical offsets and page numbers."""
    names = ("lighting", "audio", "seating", "parking", "displays", "access")
    text = tuple(f"Hall {i + 1}. Confirm the {names[i % 6]} plan before opening. "
                 "Put the updated checklist at the information desk."
                 for i in range(18))
    g = Pipeline((48, 24, 2) + text)
    offset = 2  # Source slot containing the title height.
    contents = []
    for i in range(len(text)):
        lines = g.add(_wrap, i + 3, 0)
        height = g.add(lambda lines: len(lines) + 1, lines)
        page = g.add(lambda start, limit: 1 + start // limit, offset, 1)
        contents.append(g.add(lambda n, lines: (n, lines[0]), page, lines))
        offset = g.add(lambda start, h: start + h, offset, height)
    last = g.add(lambda end, limit: (end + limit - 1) // limit, offset, 1)
    patches = [{} for _ in range(144)]
    for t, p in enumerate(patches):
        if t and t % 4 == 0:
            p[0] = (48, 39, 31, 39)[(t // 4) % 4]
        if t and t % 17 == 0:
            p[1] = (24, 36)[(t // 17) % 2]
        if t and t % 11 == 0:
            i = (5 * (t // 11)) % len(text)
            p[i + 3] = text[i] + " Check again at noon."
    return g, (last, *contents), patches


def _levels(black):
    return bytes(max(0, (x - black) * 255 // (255 - black)) for x in range(256))


def exposure():
    """Grayscale tile inspection with an adjustable black point and threshold."""
    tiles = tuple(bytes((j * 29 + i * 11 + j // 8) % 256 for j in range(128))
                  for i in range(16))
    g = Pipeline((0, 230) + tiles)
    lut = g.add(_levels, 0)
    warnings, averages = [], []
    for i in range(len(tiles)):
        mapped = g.add(bytes.translate, i + 2, lut)
        bright = g.add(lambda pixels, limit: sum(v >= limit for v in pixels), mapped, 1)
        dark = g.add(lambda pixels: pixels.count(0), mapped)
        warnings.append(g.add(lambda lo, hi: "flag" if lo > 12 or hi > 15 else "ok",
                              dark, bright))
        averages.append(g.add(lambda pixels: sum(pixels) // len(pixels), mapped))
    flagged = g.add(lambda *marks: marks.count("flag"), *warnings)
    patches = [{} for _ in range(144)]
    for t, p in enumerate(patches):
        if t and t % 3 == 0:
            p[0] = (0, 12, 28, 12)[(t // 3) % 4]
        if t and t % 7 == 0:
            p[1] = (230, 210, 245, 210)[(t // 7) % 4]
        if t and t % 17 == 0:
            i = (3 * (t // 17)) % len(tiles)
            p[i + 2] = bytes(10) + tiles[i][10:]
    return g, (flagged, *warnings, *averages), patches


def cabinets():
    """Cut lists for every combination of eight independent depth choices."""
    g = Pipeline((0,) * 8)
    tickets = []
    for bay in range(8):
        depth = g.add(lambda deep: 300 + 150 * deep, bay)
        sides = g.add(lambda d, h=1750 + bay * 30: (2, h, d), depth)
        shelves = g.add(lambda d, w=560 + bay * 20: (5, w - 36, d - 12), depth)
        area = g.add(lambda *parts: sum(n * a * b for n, a, b in parts), sides, shelves)
        trim = g.add(lambda *parts: sum(2 * n * (a + b) for n, a, b in parts),
                     sides, shelves)
        cost = g.add(lambda a, t: (3 * a + 500 * t + 999) // 1000, area, trim)
        tickets.append(g.add(lambda *fields: fields, sides, shelves, area, trim, cost))
    # Reflected Gray order visits every design once, changing one option.
    patches = [{}]
    for t in range(1, 256):
        bit = (t & -t).bit_length() - 1
        patches.append({bit: ((t ^ (t >> 1)) >> bit) & 1})
    return g, tuple(tickets), patches


def grid(kind):
    """Stress the admission rule and the cost of unique joint inputs."""
    if kind == "pairs":
        g = Pipeline((0, 0))
        point = g.add(lambda x, y: (x, y), 0, 1)
        patches = [{0: t % 12, 1: t // 12} for t in range(144)]
    else:
        g = Pipeline((0,))
        period = 4 if kind == "fold" else 144
        point = g.add(lambda t: divmod(t % period, 12), 0)
        patches = [{0: t} for t in range(144)]
    origin = g.add(lambda p: (32 * p[0], 24 * p[1]), point)
    bounds = g.add(lambda p: (*p, p[0] + 31, p[1] + 23), origin)
    label = g.add(lambda p: f"tile-{p[0]}-{p[1]}", point)
    return g, (bounds, label), patches


def examples():
    for name, build in (("invoice", invoice), ("pages", pages), ("exposure", exposure),
                        ("cabinets", cabinets)):
        yield name, build()
    for name in ("unique", "pairs", "fold"):
        yield name, grid(name)


def main():
    import sys

    print("case mode frames calls stage_visits arg_reads output_fields value_slots joint_cells fold_codes")
    for name, case in examples():
        reference, direct = run(*case, mode="direct")
        for mode in ("direct", "snapshot", "dirty", "memo", "replan", "batch", "auto"):
            rows, counts = (reference, direct) if mode == "direct" else run(*case, mode=mode)
            if rows != reference:
                raise AssertionError((name, mode))
            print(name, mode, len(rows), *(counts[k] for k in
                  ("calls", "visits", "arg_reads", "output_fields", "value_slots",
                   "joint_key_cells", "fold_codes")))
            if "--detail" in sys.argv:
                print(" ", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
