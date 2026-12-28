"""First occurrence in immutable ordered rows, with an optional prefix limit."""


def direct(rows, key, wanted, start=0):
    for i in range(start, len(rows)):
        if key(rows[i]) == wanted:
            return i
    return -1


class TwoTouch:
    """Promote a row during its second scan. Retain its first matching index."""

    def __init__(self, rows, key, limit=None):
        self.rows = rows
        self.key = key
        self.limit = len(rows) if limit is None else min(limit, len(rows))
        self.table = {}
        self.ready = self.seen = 0

    def find(self, wanted):
        if self.ready:
            hit = self.table.get(wanted)
            if hit is not None:
                return hit
            if self.ready == len(self.rows):
                return -1

        rows, key = self.rows, self.key
        # Revisited rows come first. Fuse insertion with their last scan.
        for i in range(self.ready, self.seen):
            item = key(rows[i])
            self.table.setdefault(item, i)
            if item == wanted:
                self.ready = i + 1
                return i

        self.ready = self.seen
        result = direct(rows, key, wanted, self.seen)
        self.seen = self.limit if result < 0 else min(self.limit, result + 1)
        return result


# The remaining code instruments the alternatives and checks their outputs.
class _Meter(dict):
    def __init__(self, key):
        super().__init__()
        self.project = key
        self.visits = self.updates = self.probes = 0

    def key(self, row):
        self.visits += 1
        return self.project(row)

    def setdefault(self, item, position):
        self.updates += 1
        return super().setdefault(item, position)

    def get(self, item):
        self.probes += 1
        return super().get(item)


def _fixed(rows, meter, requests, limit, defer):
    # Rent until past scan work above one probe can pay for the fixed prefix.
    # With defer=False, build the entire eligible prefix before the first query.
    credit = 0
    built = False
    output = []
    for wanted in requests:
        if not built and (not defer or credit >= 2 * limit):
            for i in range(limit):
                meter.setdefault(meter.key(rows[i]), i)
            built = True
        if built:
            result = meter.get(wanted)
            if result is None:
                result = direct(rows, meter.key, wanted, limit)
        else:
            result = direct(rows, meter.key, wanted)
            depth = len(rows) if result < 0 else result + 1
            credit += min(depth, limit) - 1
        output.append(result)
    return tuple(output)


def _memo(rows, meter, requests):
    for wanted in requests:
        hit = meter.get(wanted)
        if hit is None:
            hit = direct(rows, meter.key, wanted)
            meter.setdefault(wanted, hit)
        yield hit


def compare(label, rows, key, requests, limit=None):
    limit = len(rows) if limit is None else limit
    reference = None
    print(f"\n{label}  n={len(rows)} q={len(requests)} k={limit}")
    print("method       build  scan    put   get  kept   units")
    for name in ("direct", "memo", "eager", "credit", "two-touch"):
        meter = _Meter(key)
        if name == "direct":
            result = tuple(direct(rows, meter.key, x) for x in requests)
            reference = result
        elif name == "memo":
            result = tuple(_memo(rows, meter, requests))
        elif name in ("eager", "credit"):
            result = _fixed(rows, meter, requests, limit, name == "credit")
        else:
            engine = TwoTouch(rows, meter.key, limit)
            engine.table = meter
            result = tuple(engine.find(x) for x in requests)
        assert result == reference and all(type(i) is int for i in result)
        build = meter.updates if name in ("eager", "credit") else 0
        units = meter.visits + meter.updates + meter.probes
        print(f"{name:10} {build:6} {meter.visits - build:5} {meter.updates:6}"
              f" {meter.probes:5} {len(meter):5} {units:7}")


def _rgb(i):
    return (i, (i * 3) % 256, 255 - i)


def demo():
    # Distinct projected columns in a wide table, requested in reverse order.
    columns = tuple(f"FIELD-{i}" for i in range(4096))
    names = tuple(f"field-{i}" for i in range(127, 63, -1))
    compare("columns", columns, str.casefold, names)
    compare("columns-capped", columns, str.casefold, names, 32)

    # Convert literal RGB triples to palette positions, retaining duplicate order.
    palette = tuple(_rgb(i % 240) for i in range(256))
    pixels = tuple(_rgb(i % 256) for i in range(512))
    compare("palette", palette, tuple, pixels)

    # Locate first occurrence of an event code in a chronological trace.
    events = tuple((i * 10, i % 1024) for i in range(4096))
    for label, codes in (
        ("rare-then-hot", (-1,) + tuple(i % 4 for i in range(127))),
        ("head-only", (0,) * 128),
        ("one-miss", (-1,)),
        ("two-misses", (-1, -2)),
        ("distinct-misses", tuple(range(-32, 0))),
        ("repeat-miss", (-1,) * 32),
    ):
        compare(label, events, lambda row: row[1], codes)
    compare("two-misses-capped", events, lambda row: row[1], (-1, -2), 32)


if __name__ == "__main__":
    demo()
