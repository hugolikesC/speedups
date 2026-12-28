"""One purchase budget per immutable input. Run with python3 -B experiment.py."""


class Shared:
    def __init__(self, data, price):
        self.data = data
        self.left = price
        self.index = None

    def prefer(self, extra):
        """Use the index iff it saves work and this request reaches the price."""
        if extra <= 0:
            return False
        if extra < self.left:
            self.left -= extra
            return False
        if self.index is None:
            self.index = self.build()
            self.left = 0
        return True

    def storage(self, size=0):
        return [None] * size


class Layout(Shared):
    """Height of a half-open interval of rows."""
    def __init__(self, rows):
        super().__init__(rows, 2 * len(rows) + 1)

    def build(self):
        prefix = self.storage()
        total = 0
        prefix.append(total)
        for height in self.data:
            total += height
            prefix.append(total)
        return prefix

    def direct(self, interval):
        a, b = interval
        return sum(self.data[i] for i in range(a, b))

    def apply(self, interval):
        a, b = interval
        if self.prefer(b - a - 2):
            return self.index[b] - self.index[a]
        return self.direct(interval)


class Tones(Shared):
    """Apply a common stack of byte-to-byte lookup tables to a pixel run."""
    def __init__(self, layers):
        super().__init__(layers, 256 * (len(layers) + 1))

    def shade(self, pixel):
        for layer in self.data:
            pixel = layer[pixel]
        return pixel

    def build(self):
        table = self.storage()
        for value in range(256):
            table.append(self.shade(value))
        return table

    def direct(self, pixels):
        return tuple(self.shade(p) for p in pixels)

    def apply(self, pixels):
        if self.prefer(len(pixels) * (len(self.data) - 1)):
            return tuple(self.index[p] for p in pixels)
        return self.direct(pixels)


class Labels(Shared):
    """First matching translation for each small integer token, or None."""
    def __init__(self, rows):
        super().__init__(rows, 64 + 2 * len(rows))

    def build(self):
        table = self.storage(64)
        for code, text in reversed(self.data):
            table[code] = text
        return table

    def scan(self, key):
        for code, text in self.data:
            if key == code:
                return text
        return None

    def direct(self, tokens):
        return tuple(self.scan(key) for key in tokens)

    def find(self, key):
        if self.index is not None:
            return self.index[key]
        code, text = self.data[0]
        if key == code:
            return text
        n = len(self.data)
        cap = min(n, self.left)
        for i in range(1, cap):
            code, text = self.data[i]
            if key == code:
                self.prefer(i)  # i + 1 reads versus one
                return text
        if cap == n:
            self.prefer(n - 1)
            return None
        # An unfinished search needs at least one further read.
        self.prefer(cap)
        return self.index[key]

    def apply(self, tokens):
        return tuple(self.find(key) for key in tokens)


# Everything below is instrumentation or synthetic input.
class _Buffer:
    def __init__(self, values, stats, field):
        self.values, self.stats, self.field = values, stats, field

    def __len__(self):
        return len(self.values)

    def __iter__(self):
        for i in range(len(self.values)):
            yield self[i]

    def __getitem__(self, i):
        value = self.values[i]
        self.stats[self.field] += 1
        return value

    def append(self, value):
        self.values.append(value)
        self.stats["writes"] += 1

    def __setitem__(self, i, value):
        self.values[i] = value
        self.stats["writes"] += 1


def measured(kind, source):
    counts = dict(scan=0, build=0, writes=0, lookups=0, tests=0, debits=0)

    class Observed(kind):
        def storage(self, size=0):
            counts["writes"] += size
            return _Buffer(super().storage(size), counts, "lookups")

        def build(self):
            old = counts["scan"]
            result = super().build()
            counts["build"] = counts["scan"] - old
            counts["scan"] = old
            assert counts["build"] + counts["writes"] == price
            return result

        def prefer(self, extra):
            counts["tests"] += 1
            counts["debits"] += int(0 < extra < self.left)
            return super().prefer(extra)

        def cost(self):
            return sum(counts[k] for k in ("scan", "build", "writes", "lookups"))

    if kind is Tones:
        data = tuple(_Buffer(row, counts, "scan") for row in source)
    else:
        data = _Buffer(source, counts, "scan")
    obj = Observed(data)
    price = obj.left
    obj.stats = counts
    return obj


def compare(kind, source, requests):
    direct = measured(kind, source)
    shared = measured(kind, source)
    eager = measured(kind, source)
    price = eager.left
    eager.prefer(price)
    local = {}
    outputs = 0
    for client, request in requests:
        if client not in local:
            local[client] = measured(kind, source)
        answer = direct.direct(request)
        outputs += 1 if kind is Layout else len(answer)
        for plan in (eager, shared, local[client]):
            got = plan.apply(request)
            assert type(got) is type(answer) and got == answer
        # Verify the stronger additive bound on every prefix.
        base = eager.cost() - price
        excess = direct.cost() - base
        assert excess >= 0
        assert (shared.index is not None) == (excess >= price)
        assert shared.cost() <= base + 2 * min(price, excess)
    return (len(local), len(requests), outputs, direct.cost(), eager.cost(),
            sum(x.cost() for x in local.values()), shared.cost(),
            *shared.stats.values(), len(shared.index) if shared.index else 0)


def demo():
    rows = tuple(14 + i % 7 for i in range(128))
    layers = tuple(tuple((x * m + 7) % 256 for x in range(256))
                   for m in (3, 7, 11, 13))
    words = tuple((i % 19, "word" + str(i)) for i in range(24))

    def fan(sizes, make):
        return [(c, make(c, w)) for w in sizes for c in range(24)]

    def pixels(c, n):
        return tuple((17 * i + c) % 256 for i in range(n))

    def tokens(c, n):
        return tuple((7 * c + 5 * i) % 23 for i in range(n))

    print("case users calls outputs direct eager separate shared",
          "scan build writes lookups tests debits retained")
    for name, kind, data, jobs in (
        ("rows", Layout, rows, fan((1, 5, 32, 2, 64), lambda c, w: (c, c + w))),
        ("tones", Tones, layers, fan((0, 1, 8, 32, 128), pixels)),
        ("words", Labels, words, fan(range(5), tokens)),
        ("one-large", Tones, layers, [(0, pixels(0, 1024))]),
        ("tiny", Layout, rows, fan((1, 2, 0), lambda c, w: (c, c + w))),
        ("first", Labels, words, fan((16,), lambda c, w: (0,) * w)),
        ("stop", Layout, rows, [(0, (0, w)) for w in (128, 128, 6, 3)]),
        ("miss", Labels, words, [(0, (63,) * 5)]),
    ):
        print(name, *compare(kind, data, jobs))


if __name__ == "__main__":
    demo()
