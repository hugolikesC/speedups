"""Ordered rule evaluation using transposed categorical tests."""

from random import Random


def _price(cents, matches):
    ledger = []
    for code, rate, extra in matches:
        cents = max(0, (cents * (10000 + rate) + 5000) // 10000 + extra)
        ledger.append((code, cents))
    return cents, tuple(ledger)


def _paint(width, matches):
    return tuple((ink, max(1, width + delta)) for ink, delta in matches)


def _route(default, matches):
    return next(matches, default)


def _run(payload, implementation):
    app, sizes, rules, batches = payload
    finish = {'price': _price, 'paint': _paint, 'route': _route}[app]
    engine = implementation(sizes, rules)
    answers = []
    for pos, remove, insert, records in batches:
        if remove or insert:
            engine.splice(pos, remove, insert)
        for fields, arg in records:
            answers.append(finish(arg, engine.matches(fields)))
    return tuple(answers)


class _Rows:
    def __init__(self, sizes, rules):
        self.rows = list(rules)

    def splice(self, pos, remove, insert):
        self.rows[pos:pos+remove] = insert

    def matches(self, fields):
        for tests, action in self.rows:
            for col, value in tests:
                if fields[col] != value:
                    break
            else:
                yield action


def _pack(rules):
    compiled = []
    for tests, action in rules:
        mask = wanted = 0
        for col, value in tests:
            shift = col * 8
            byte = 255 << shift
            if mask & byte and (wanted >> shift) & 255 != value:
                wanted = -1  # conflicting requirements can never match
                break
            mask |= byte
            wanted |= value << shift
        compiled.append((mask, wanted, action))
    return compiled


class _Packed:
    def __init__(self, sizes, rules):
        self.sizes = sizes
        self.rows = _pack(rules)
        self._partition()

    def _partition(self):
        # If a field is required everywhere, inspect only its ordered bucket.
        self.buckets = None
        if not self.rows:
            return
        common = -1
        for mask, _, _ in self.rows:
            common &= mask
            if not common:
                return
        shift = (common & -common).bit_length() - 1
        self.pivot = shift // 8
        self.buckets = [[] for _ in range(self.sizes[self.pivot])]
        for row in self.rows:
            if row[1] >= 0:
                self.buckets[(row[1] >> shift) & 255].append(row)

    def splice(self, pos, remove, insert):
        self.rows[pos:pos+remove] = _pack(insert)
        self._partition()

    def matches(self, fields):
        word = int.from_bytes(fields, 'little')
        rows = self.rows if self.buckets is None else self.buckets[fields[self.pivot]]
        for mask, wanted, action in rows:
            if word & mask == wanted:
                yield action


def _columns(sizes, rules):
    # First collect explicit requirements. Wildcards enter every value's mask.
    columns = [[0] * size for size in sizes]
    full = (1 << len(rules)) - 1
    for i, (tests, _) in enumerate(rules):
        bit = 1 << i
        for col, value in tests:
            columns[col][value] |= bit
    for column in columns:
        seen = conflicts = 0
        for bits in column:
            conflicts |= bits & seen
            seen |= bits
        free = full ^ seen
        for j, bits in enumerate(column):
            column[j] = free | (bits & ~conflicts)
    return columns


class _Index:
    def __init__(self, sizes, rules):
        self.sizes = sizes
        self.actions = [action for _, action in rules]
        self.columns = _columns(sizes, rules)
        self._order()

    def _order(self):
        self.full = (1 << len(self.actions)) - 1
        # Probe the column with the smallest worst-case survivor count first.
        relevant = ((col, masks) for col, masks in enumerate(self.columns)
                    if any(bits != self.full for bits in masks))
        self.order = sorted(relevant,
                            key=lambda pair: max(map(int.bit_count, pair[1])))

    def splice(self, pos, remove, insert):
        patch = _columns(self.sizes, insert)
        low = (1 << pos) - 1
        old_end, new_end = pos + remove, pos + len(insert)
        for column, new in zip(self.columns, patch):
            for j, old in enumerate(column):
                column[j] = (old & low) | (new[j] << pos) | ((old >> old_end) << new_end)
        self.actions[pos:old_end] = [action for _, action in insert]
        self._order()

    def matches(self, fields):
        live = self.full
        for col, accepted in self.order:
            live &= accepted[fields[col]]
            if not live:
                return
        if live == self.full:
            yield from self.actions
            return
        while live:
            bit = live & -live
            yield self.actions[bit.bit_length() - 1]
            live ^= bit


def direct(payload):
    return _run(payload, _Rows)


def strong(payload):
    return _run(payload, _Packed)


def optimized(payload):
    return _run(payload, _Index)


def label():
    return ('Apply parcel surcharges and discounts in tariff order',
            'Build ordered map stroke layers for each road segment',
            'Route service requests to the first matching support queue',
            'Repaint a small map with many overlapping style rules and edits')


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def selector(sizes, length, first):
        columns = [first]
        while len(columns) < length:
            col = draw(len(sizes))
            if col not in columns:
                columns.append(col)
        return tuple((c, draw(sizes[c])) for c in columns)

    def tariffs():
        # Zone, weight, service, package, pickup, season, account class.
        sizes = (6, 5, 4, 3, 4, 3, 4)

        def tariff(code):
            terms = selector(sizes, 3 + draw(2), draw(3))
            return terms, (code, 25 * (draw(41) - 16), draw(171) - 45)

        initial = tuple(tariff(i) for i in range(192))
        batches = []
        for day in range(4):
            zone = draw(6)
            records = []
            for _ in range(32):
                fields = bytes((zone, draw(5), draw(4), draw(3), draw(4), day % 3, draw(4)))
                records.append((fields, 500 + fields[1] * 270 + draw(200)))
            add = (tariff(192 + day),) if day else ()
            batches.append((draw(48), int(day == 2) * 2, add, tuple(records)))
        return 'price', sizes, initial, tuple(batches)

    def map_tiles(dense):
        # Road type, zoom, surface, district, bridge, lane class, theme, usage.
        sizes = (8, 4, 4, 5, 3, 3, 2, 4)

        def layer():
            if dense:
                terms = ((6, draw(2)),) if draw(3) else ()
            else:
                terms = selector(sizes, 3 + draw(2), 0)
            return terms, (draw(1 << 24), draw(9) - 3)

        initial = tuple(layer() for _ in range(48 if dense else 192))
        batches = []
        for tile in range(12 if dense else 4):
            zoom, area, theme = draw(4), draw(5), draw(2)
            records = []
            for _ in range(8 if dense else 32):
                fields = bytes((draw(8), zoom, draw(4), area, draw(3), draw(3), theme, draw(4)))
                records.append((fields, 1 + zoom + fields[5]))
            if tile and (dense or tile == 2):
                batches.append((draw(40), 2, (layer(), layer()), tuple(records)))
            else:
                batches.append((0, 0, (), tuple(records)))
        return 'paint', sizes, initial, tuple(batches)

    def queues():
        # Channel, product, severity, region, tier, issue type, shift, language.
        sizes = (5, 7, 4, 6, 3, 4, 3, 4)
        rows = tuple((selector(sizes, 4, draw(8)), 'desk-' + str(draw(24)))
                     for _ in range(256))
        records = tuple((bytes(draw(n) for n in sizes), 'general') for _ in range(144))
        return 'route', sizes, rows, ((0, 0, (), records),)

    return {'first': tariffs(), 'second': map_tiles(False),
            'third': queues(), 'adverse': map_tiles(True)}
