"""Compare page selection and immutable payload sharing. No timing or file I/O."""

from array import array
from collections import Counter
from itertools import product
from random import Random


def writes(w):
    """Explicit payload writes, including preprocessing and projection buffers."""
    return sum(w[k] for k in ("table", "index_bytes", "mask_copy", "staging",
                              "output", "samples", "patterns", "orders", "vectors"))


def ranks(items):
    order = {}
    pattern = bytes(order.setdefault(k, len(order)) for k in items)
    return pattern, order


def candidates(pages, work):
    """Equal full patterns agree on ranks within any fixed sample of positions."""
    tags = []
    for ids in pages:
        n = len(ids)
        m = min(n, 16)
        sample, _ = ranks(ids[(2*j+1)*n//(2*m)] for j in range(m))
        tags.append((n, sample))
        work["samples"] += m
        work["index_reads"] += m
    counts = Counter(tags)
    return [counts[tag] > 1 for tag in tags]


class Planes:
    """Fixed ID pages, pure staged conversion, one byte per lane and position.

    full   translates every page in a changed lane
    find   discovers page numbers on the first change to each ID
    lists  builds compact page-number lists eagerly
    share  also shares expansions across equivalent ID layouts
    screen rejects singleton sample groups before exact grouping
    """

    def __init__(self, pages, sources, stages, lanes, mode="share"):
        self.pages, self.mode = pages, mode
        self.first, *self.rest = stages
        self.work = w = Counter()
        p = len(pages)
        self.code = "B" if p <= 256 else "H" if p <= 65536 else "Q"
        self.sites = None if mode == "full" else [None] * len(sources)
        self.info = [None] * p if mode in ("share", "screen") else None
        self.counts = Counter()
        self.eager = mode in ("lists", "share", "screen")
        if self.eager:
            self._index()
        elif mode not in ("full", "find"):
            raise ValueError(mode)
        self.tables = [bytearray(256) for _ in range(lanes)]
        w["table"] = 256 * lanes
        for key, record in enumerate(sources):
            if self.eager and self.sites[key] is None:
                continue
            for lane, value in enumerate(self._convert(record)):
                self.tables[lane][key] = value
                w["table"] += 1
        self.tiles = [[None] * p for _ in self.tables]
        self.columns = [()] * lanes
        self._publish([range(p)] * lanes)

    def _index(self):
        shapes = {}
        w = self.work
        check = candidates(self.pages, w) if self.mode == "screen" else None
        for i, ids in enumerate(self.pages):
            w["index_reads"] += len(ids)
            if self.info is not None and (check is None or check[i]):
                # First-use ranks are invariant under renaming local IDs.
                pattern, keys = ranks(ids)
                group = shapes.setdefault(pattern, len(shapes))
                self.info[i] = group, bytes(keys)
                self.counts[group] += 1
                w["patterns"] += len(ids)
                w["orders"] += len(keys)
            else:
                keys = set(ids)
            for key in keys:
                if self.sites[key] is None:
                    self.sites[key] = array(self.code)
                    w["arrays"] += 1
                sites = self.sites[key]
                sites.append(i)
                w["index_bytes"] += sites.itemsize
                w["groups"] += 1
        w["shapes"] = len(shapes)

    def _find(self, key):
        sites = self.sites[key]
        if sites is None:
            self.sites[key] = sites = array(self.code)
            self.work["arrays"] += 1
            for i, ids in enumerate(self.pages):
                pos = ids.find(key)
                self.work["finds"] += 1
                self.work["index_reads"] += len(ids) if pos < 0 else pos + 1
                if pos >= 0:
                    sites.append(i)
                    self.work["groups"] += 1
                    self.work["index_bytes"] += sites.itemsize
        return sites

    def _convert(self, record):
        self.work["decodes"] += 1
        self.work["input_bytes"] += len(record)
        self.work["stage_results"] += 1 + len(self.rest)
        args = self.first(record)
        for stage in self.rest:
            args = stage(*args)
        return args

    def _publish(self, dirty):
        w = self.work
        for lane, selected in enumerate(dirty):
            if not selected:
                continue
            table, tiles = self.tables[lane], self.tiles[lane]
            memo = {} if self.info is not None and len(selected) > 1 else None
            for page in selected:
                ids = self.pages[page]
                w["pages"] += 1
                key = None
                if memo is not None and self.info[page] is not None:
                    group, order = self.info[page]
                    if self.counts[group] > 1 and len(order) < len(ids):
                        values = order.translate(table)
                        w["project"] += len(order)
                        if values is not order:
                            w["vectors"] += len(values)
                        key = (group, values)
                        w["probes"] += 1
                        cached = memo.get(key)
                        if cached is not None:
                            tiles[page] = cached
                            continue
                result = ids.translate(table)
                w["translations"] += len(ids)
                if result is not ids:
                    w["output"] += len(result)
                if key is not None:
                    memo[key] = result
                    w["fills"] += 1
                tiles[page] = result
            self.columns[lane] = tuple(tiles)
            w["refs"] += len(tiles)
        self.reply = tuple(self.columns)
        w["refs"] += len(self.columns)

    def value(self):
        return self.reply

    def apply(self, updates):
        if not updates:
            return self.reply
        dirty = [set() for _ in self.tables]
        for key, record in updates.items():
            sites = self.sites[key] if self.sites is not None else None
            if self.eager and sites is None:
                continue
            for lane, v in enumerate(self._convert(record)):
                table = self.tables[lane]
                self.work["compares"] += 1
                if table[key] == v:
                    continue
                table[key] = v
                self.work["table"] += 1
                if self.mode == "full":
                    dirty[lane] = range(len(self.pages))
                else:
                    if sites is None:
                        sites = self._find(key)
                    dirty[lane].update(sites)
                    self.work["address_reads"] += sites.itemsize * len(sites)
        if any(dirty):
            self._publish(dirty)
        return self.reply


# A spreadsheet exporter. Each sheet has its own style IDs plus a shared heading.
def metrics(points, padding, number_format):
    return (4*points + 2)//3 + 2*padding, padding, number_format & 3


def workbook(case, n=32):
    rng = Random(824)
    pages, records = [], [bytes((18, 3, 0))]
    for sheet in range(n):
        base = len(records)
        for role in range(7):
            pt = 8 + sheet if case.startswith("values") and role == 0 else 9 + role
            records.append(bytes((pt, role % 3, 4*sheet + (role + 1) % 4)))
        body = [base + c for c in (0, 0, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 5)] * 14
        if case == "shuffled":
            rng.shuffle(body)
        elif case == "blind":  # Shuffle everything except the sample column.
            pool = [v for j, v in enumerate(body) if j % 16 != 8]
            rng.shuffle(pool)
            body = [v if j % 16 == 8 else pool.pop() for j, v in enumerate(body)]
        pages.append(bytes([0]*16 + body + [base+6]*16))
    assert len(set(pages)) == n and len(set(records)) == len(records)
    if case == "local":
        updates = [{1+7*i: bytes((16, 0, 4*i+1))} for i in range(4)]
    elif case == "values-27":
        updates = [{0: bytes((pt, 3, 0))} for pt in range(19, 46)]
    else:
        updates = [{0: bytes((pt, 3, 0))} for pt in (20, 22, 19, 17)]
    return tuple(pages), tuple(records), (tuple, metrics), 3, updates


def reference(pages, records, stages, lanes):
    rows = []
    first, *rest = stages
    for record in records:
        row = first(record)
        for step in rest:
            row = step(*row)
        rows.append(row)
    return tuple(tuple(bytes(rows[k][j] for k in ids) for ids in pages)
                 for j in range(lanes))


def compare(case, target=None):
    pages, sources, stages, lanes, edits = case
    args = pages, sources, stages, lanes
    jobs = {m: Planes(*args, m) for m in ("full", "find", "lists", "share", "screen")}
    if target is not None:
        for m in ("packed", "indexed", "posted", "auto"):
            jobs[m] = target.View(*args, m)
    cold = {m: v.work.copy() for m, v in jobs.items()}
    records, history = list(sources), []
    previous = None
    for batch in (None, *edits):
        if batch is not None:
            for k, value in batch.items():
                records[k] = value
        wanted = reference(pages, records, stages, lanes)
        lengths = [len(b) for x, y in zip(previous or (), wanted)
                   for a, b in zip(x, y) if a != b]
        for m, view in jobs.items():
            old = view.value()
            start = view.work["pages"]
            translated = view.work["translations"]
            if batch is not None:
                pairs = tuple(reversed(tuple(batch.items())))
                changes = dict(pairs)
                answer = view.apply(changes)
                assert tuple(changes.items()) == pairs
                changes.clear()
            else:
                answer = old
            assert answer == wanted == view.value(), (m, batch)
            assert type(answer) is tuple and all(type(col) is tuple and
                   all(type(page) is bytes for page in col) for col in answer)
            if previous is not None and m not in ("full", "packed", "auto"):
                assert view.work["pages"] - start == len(lengths), (m, "dirty set")
                delta = view.work["translations"] - translated
                if m in ("find", "lists", "indexed"):
                    assert delta == sum(lengths)
                else:
                    assert delta <= sum(lengths)
                for x, y in zip(old, answer):
                    assert all(a != b or a is b for a, b in zip(x, y))
            history.append((answer, wanted))
        previous = wanted
    assert all(got == want for got, want in history)
    for k in ("translations", "output", "project", "probes", "fills", "pages", "refs"):
        assert jobs["share"].work[k] == jobs["screen"].work[k], k
    return {m: (cold[m], v.work - cold[m]) for m, v in jobs.items()}


def edges(target):
    a, b, c = b"\x01\x02", b"\x04\x07", b"\x09\x02"
    pages = (b"", b"\0\1\0", b"\2\3\2", b"\1\0\1", b"\4"*9, b"\4"*9)
    edits = [{}, {2: c}, {1: c, 3: c, 2: a}, {0: c, 1: a}, {5: b}, {0: a, 1: b}]
    compare((pages, (a, b, a, b, c, c), (tuple,), 2, edits), target)
    source = tuple(bytes((i, 255-i)) for i in range(256))
    wide = (bytes(range(256)) + b"\0",) + (b"\xff\0",) * 256
    compare((wide, source, (tuple,), 2, [{255: a, 0: b}, {255: source[255]}]), target)
    compare(((), source, (tuple,), 2, [{1: b}]), target)
    compare(((b"\0\1", b"\1\0"), (bytes((12, 1, 3)), bytes((10, 2, 2))),
             (tuple, metrics), 3, [{0: bytes((12, 1, 7))},
                                   {0: bytes((12, 1, 4)), 1: bytes((10, 2, 1))}]), target)
    # All words of length 0..4 on three IDs under all 27 ternary assignments.
    pages = tuple(bytes(r) for n in range(5) for r in product(range(3), repeat=n))
    edits = [{i: bytes([v]) for i, v in enumerate(row)} for row in product(range(3), repeat=3)]
    compare((pages, (b"\0",)*3, (tuple,), 1, edits), target)


def check_heading(n, stats):
    # Each of the three initial lanes and four updates needs one expansion.
    a, b = stats["share"]
    w = a + b
    assert w["fills"] == 7 and w["probes"] == 7*n
    assert w["translations"] == 7*256 and w["project"] == 7*8*n
    assert w["refs"] == 3*(n+1) + 4*(n+3)
    cold, warm = stats["lists"]
    assert writes(cold + warm) - writes(w) == 7*256*(n-1) - 320*n
    if "indexed" in stats:
        x, y = stats["indexed"]
        q = (n+7)//8
        assert y["output"] == b["output"] * n == 4*256*n
        extra = 2*(1+7*n)*q + 8*n + 4*q
        assert writes(x + y) - sum(map(writes, stats["packed"])) == extra


def main(target=None):
    if not __debug__:
        raise RuntimeError("run without -O to enable the checks")
    edges(target)
    cases = [(f"heading-{n}", workbook("heading", n)) for n in (4, 16, 32)]
    cases += [(name, workbook(name)) for name in
              ("local", "shuffled", "blind", "values", "values-27")]
    if target is not None:
        for name in ("ink", "box", "shift"):
            pages, src, stages, edits = target.sample(name, 1)
            cases.append((name, (pages, src, stages, 4, edits)))
    print("case method setup_B edit_B edit_out_B total_B reads address_B index_B",
          "mask_copy_B mask_ors translate_B project_B key_B probes fills refs decodes")
    for name, case in cases:
        stats = compare(case, target)
        if name.startswith("heading-"):
            check_heading(len(case[0]), stats)
        if name == "values-27":
            for mode, tie in (("share", 26), ("screen", 24)):
                base, warm = stats["lists"]
                other, edits = stats[mode]
                assert writes(base) - writes(other) == 256*tie
                assert writes(edits) - writes(warm) == 256*27
        for mode, (setup, edit) in stats.items():
            w = setup + edit
            print(name, mode, writes(setup), writes(edit), edit["output"], writes(w),
                  w["index_reads"], w["address_reads"], w["index_bytes"],
                  w["mask_copy"], w["mask_ors"], w["translations"], w["project"],
                  w["samples"] + w["patterns"] + w["project"], w["probes"], w["fills"],
                  w["refs"], w["decodes"])
    print("All ordered snapshots and retained replies passed.")


if __name__ == "__main__":
    main()
