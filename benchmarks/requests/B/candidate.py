"""Pull-based reuse of conditional questions with change stamps."""


class _Question:
    __slots__ = ("q", "checked", "changed", "value", "direct", "cover", "children")

    def __init__(self, q):
        self.q = q
        self.checked = 0


class _Engine:
    def __init__(self, initial, count, compute):
        self.inputs = list(initial)
        self.compute = compute
        self.nodes = [None] * count
        self.current = None
        self.epoch = 1
        # Reuse 1024 buckets for larger inputs. Collisions can only force
        # extra validation. Repeating references keeps the lookup cheap.
        n = len(initial)
        bits = [1 << i for i in range(min(n, 1024))]
        self.bits = bits * ((n + 1023) // 1024)
        self.planes = [0]
        self.since = {}
        self.pending = 0

    def _advance(self, dirty):
        # Store the *latest* edit epoch of every bucket, one bit plane at
        # a time. Only at a power of two do we need an additional plane.
        self.since = {self.epoch: dirty}
        self.epoch += 1
        t = self.epoch
        clean = ~dirty
        for i, plane in enumerate(self.planes):
            self.planes[i] = plane | dirty if t & 1 else plane & clean
            t >>= 1
        if t:
            self.planes.append(dirty)
        self.pending = 0

    def _changes_since(self, last):
        # Compare all bucket stamps to last in parallel, low bits first.
        # A higher unequal bit overrides the comparison of the lower bits.
        stamp, dirty = last, 0
        for plane in self.planes:
            dirty = dirty & plane if stamp & 1 else dirty | plane
            stamp >>= 1
        self.since[last] = dirty
        return dirty

    def apply(self, edits, requests):
        if edits:
            inputs, bits = self.inputs, self.bits
            dirty = 0
            for i, value in edits.items():
                old = inputs[i]
                if type(old) is not type(value) or old != value:
                    inputs[i] = value
                    dirty |= bits[i]
            self.pending |= dirty
        if not requests:
            return ()
        if self.pending:
            self._advance(self.pending)

        nodes, now = self.nodes, self.epoch
        out = []
        for q in requests:
            node = nodes[q]
            if node is None:
                nodes[q] = node = _Question(q)
            if node.checked != now:
                self._pull(node)
            out.append(node.value)
        return tuple(out)

    def _read(self, i):
        self.current.direct |= self.bits[i]
        return self.inputs[i]

    def _ask(self, q):
        child = self.nodes[q]
        if child is None:
            self.nodes[q] = child = _Question(q)
        if child.checked != self.epoch:
            self._pull(child)
        parent = self.current
        parent.children[child] = None
        parent.cover |= child.cover
        return child.value

    def _pull(self, node):
        now, last = self.epoch, node.checked
        if last:
            dirty = self.since.get(last)
            if dirty is None:
                dirty = self._changes_since(last)
            if not (dirty & node.cover):
                node.checked = now
                return
            if not (dirty & node.direct):
                # Follow only the prefix that is still known to be live.
                cover = node.direct
                for child in node.children:
                    if child.checked != now:
                        self._pull(child)
                    if child.changed > last:
                        break
                    cover |= child.cover
                else:
                    # Equal child values can have new dependencies.
                    node.cover = cover
                    node.checked = now
                    return

        # Each evaluation replaces the entire trace. The ordered dictionary
        # records repeated questions just once, in first-observation order.
        outer = self.current
        self.current = node
        node.direct = node.cover = 0
        node.children = {}
        value = self.compute(node.q, self._read, self._ask)
        self.current = outer
        node.children = tuple(node.children)
        node.cover |= node.direct
        if not last or type(node.value) is not type(value) or node.value != value:
            node.value = value
            node.changed = now
        node.checked = now


def make(initial, count, compute):
    """Start an independent stream with no predeclared dependencies."""
    return _Engine(initial, count, compute)
