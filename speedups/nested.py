"""Incremental answers to nested, conditional queries."""

__all__ = ("NestedQueries",)


def _scalar(value):
    kind = type(value)
    if kind is int:
        if not -10**18 <= value <= 10**18:
            raise ValueError("integer outside [-10**18, 10**18]")
    elif value is not None and kind is not str and kind is not bytes:
        raise TypeError("expected a plain int, str, bytes or None")
    return value


def _index(i, stop):
    if type(i) is not int:
        raise TypeError("expected a plain integer index")
    if not 0 <= i < stop:
        raise IndexError("index out of range")


def _batch(edits, requests, size, count):
    if type(edits) is not dict or type(requests) is not tuple:
        raise TypeError("expected a plain dict of edits and a plain tuple of requests")
    for i, value in edits.items():
        _index(i, size)
        _scalar(value)
    for q in requests:
        _index(q, count)


class _Checked:
    """Validate the callback boundary, including the height of a cache hit."""
    __slots__ = ("fn", "size", "height", "depth", "current", "reader", "asker", "failed")

    def __init__(self, fn, size, count):
        self.fn = fn
        self.size = size
        self.height = bytearray(count)
        self.depth = 0
        self.current = self.reader = self.asker = None
        self.failed = False

    def read(self, i):
        if self.current is None:
            raise RuntimeError("read outside a computation")
        try:
            _index(i, self.size)
            return self.reader(i)
        except BaseException:
            self.failed = True
            raise

    def ask(self, q):
        parent = self.current
        if parent is None:
            raise RuntimeError("ask outside a computation")
        try:
            _index(q, len(self.height))
            if q >= parent:
                raise ValueError("a child question must have a smaller index")
            if self.depth >= 24:
                raise ValueError("query depth exceeds 24")
            answer = self.asker(q)
            # A precomputed child still counts toward the logical call path.
            child = self.height[q]
            if self.depth + child > 24:
                raise ValueError("query depth exceeds 24")
            if child >= self.height[parent]:
                self.height[parent] = child + 1
            return answer
        except BaseException:
            self.failed = True
            raise

    def __call__(self, q, read, ask):
        # One pair of engine callbacks is shared by a whole evaluation.
        outer = self.current
        if outer is None:
            self.reader, self.asker = read, ask
        self.current = q
        self.depth += 1
        self.height[q] = 1
        try:
            result = self.fn(q, self.read, self.ask)
            if self.failed:
                raise RuntimeError("compute suppressed an error from read or ask")
            return _scalar(result)
        finally:
            self.depth -= 1
            self.current = outer
            if outer is None:
                self.reader = self.asker = None


class NestedQueries:
    """Cache pure scalar computations whose dependencies can change.

    Use initial input values in a plain tuple and questions numbered from
    zero to count - 1. The callable compute(q, read, ask) may read input
    indices and ask strictly smaller question numbers. Every live path
    includes at most 24 questions. Do not retain either callback.

    All values must be plain int (magnitude <= 10**18), str, bytes or None.
    Use one caller per instance. With trusted=True the caller enforces
    all per-call input, result, order and depth requirements.
    """
    __slots__ = ("_values", "_count", "_fn", "_trusted", "_busy", "_engine", "__weakref__")

    def __init__(self, initial, count, compute, *, trusted=False):
        if type(initial) is not tuple or type(count) is not int:
            raise TypeError("expected a plain tuple and plain integer question count")
        if count < 0:
            raise ValueError("question count must be nonnegative")
        if not callable(compute) or type(trusted) is not bool:
            raise TypeError("expected a callable compute and a bool trusted flag")
        for value in initial:
            _scalar(value)
        self._values, self._count = initial, count
        self._fn, self._trusted = compute, trusted
        self._busy = False
        self._restart()

    def _restart(self):
        fn = self._fn
        if not self._trusted:
            fn = _Checked(fn, len(self._values), self._count)
        engine = _Engine(self._values, self._count, fn)
        # Keep the live input list even when discarding all cached answers.
        self._values = engine.state
        self._engine = engine

    def clear(self):
        """Discard all cached computations while keeping the current inputs."""
        if self._busy:
            raise RuntimeError("query engine already in use")
        self._engine = None

    def apply(self, edits, requests):
        """Commit edits before answering requests, including duplicate IDs.

        Checked batch errors leave inputs unchanged. If computation raises,
        all edits remain committed and the cache is discarded before retry.
        """
        if self._busy:
            raise RuntimeError("query engine already in use")
        self._busy = True
        try:
            if not self._trusted:
                _batch(edits, requests, len(self._values), self._count)
            if self._engine is None:
                self._restart()
            try:
                return self._engine.apply(edits, requests)
            except BaseException:
                self._engine = None
                raise
        finally:
            self._busy = False


# The same tracking and broad-edit logic runs in both modes.
class _Engine:
    __slots__ = (
        "state", "bits", "count", "compute", "answers", "masks", "owner",
        "groups", "pending", "known", "pressure", "seed", "pins", "guard",
        "remaining", "threshold", "light", "__weakref__",
    )

    def __init__(self, initial, count, compute):
        self.state = list(initial)
        # The cap bounds every mask. Aliases only add invalidations.
        self.bits = [1 << (i & 1023) for i in range(len(initial))]
        self.count = count
        self.compute = compute
        self._start_tracking()

    def _start_tracking(self):
        self.answers = [None] * self.count
        self.masks = [0] * self.count
        self.owner = [None] * self.count
        self.groups = [[0]]
        self.pending = self.known = self.pressure = 0
        self.seed = self.pins = self.guard = None

    def _dense(self, delta, requests):
        # A cost hint only. Broad edits or many affected roots suggest
        # that tracking each read costs more than it saves.
        touched = delta.bit_count()
        width = self.known.bit_count()
        heavy = touched >= 3 and 6 * touched >= width
        if not heavy and delta & self.masks[requests[0]]:
            sample = requests[:12]
            hits = sum(bool(delta & self.masks[q]) for q in sample)
            heavy = 4 * hits >= 3 * len(sample)
        if heavy and (self.pressure or (len(self.groups) == 1 and 4 * touched >= 3 * width)):
            self.threshold = max(1, touched // 3)
            self.remaining = 48
            self.light = 0
            return True
        self.pressure = 2 if heavy else max(0, self.pressure - 1)
        return False

    def _make_seed(self, delta):
        # Convert the answer array in place. Only fully validated entries
        # can initialize the next memo. Ellipsis is outside the scalar domain.
        seed = self.answers
        pins = []
        live = 0
        for q, group in enumerate(self.owner):
            mask = self.masks[q]
            if group is None or mask & (group[0] | delta):
                seed[q] = ...
            elif mask:
                pins.append((q, mask))
                live |= mask
        self.seed = seed
        self.pins = pins
        self.guard = {i for i, bit in enumerate(self.bits) if bit & live} if live else set()
        self.answers = self.masks = self.owner = self.groups = None

    def _edit_seed(self, edits):
        state = self.state
        for i, value in edits.items():
            old = state[i]
            if old is not value and (type(old) is not type(value) or old != value):
                break
        else:
            return
        for i, value in edits.items():
            state[i] = value
        self.light = self.light + 1 if len(edits) < self.threshold else 0
        if self.light >= 4 or not self.remaining:
            self._start_tracking()
            return
        self.remaining -= 1
        self.answers = None
        if self.guard and not self.guard.isdisjoint(edits):
            dirty = 0
            for i in self.guard.intersection(edits):
                dirty |= self.bits[i]
            self.guard.difference_update(edits)
            kept = []
            for q, mask in self.pins:
                if mask & dirty:
                    self.seed[q] = ...
                else:
                    kept.append((q, mask))
            self.pins = kept
            if not kept:
                self.guard.clear()

    def _direct(self, requests):
        answers = self.answers
        if answers is None:
            self.answers = answers = self.seed.copy()
        compute = self.compute
        read = self.state.__getitem__

        def ask(q):
            value = answers[q]
            if value is ...:
                answers[q] = value = compute(q, read, ask)
            return value

        try:
            return tuple(map(ask, requests))
        finally:
            ask = None  # Break the local recursive closure immediately.

    def apply(self, edits, requests):
        state = self.state
        bits = self.bits
        if self.owner is None:
            self._edit_seed(edits)
            if self.owner is None:
                return self._direct(requests) if requests else ()
            delta = 0  # Already applied. Tracking restarts with empty tables.
        else:
            delta = self.pending
            for i, value in edits.items():
                old = state[i]
                if old is not value and (type(old) is not type(value) or old != value):
                    state[i] = value
                    delta |= bits[i]
        if not requests:
            self.pending = delta
            return ()

        known = self.known
        self.pending = 0
        delta &= known
        groups = self.groups
        if delta:
            if self._dense(delta, requests):
                self._make_seed(delta)
                return self._direct(requests)
            # Each owner points to the union of edits since validation.
            # An expired group rejects every input-dependent answer.
            if len(groups) == 12:
                groups.pop(0)[0] = -1
            for group in groups:
                group[0] |= delta
            groups.append([0])

        current = groups[-1]
        owner = self.owner
        answers = self.answers
        masks = self.masks
        compute = self.compute
        active = 0

        def read(i):
            nonlocal active
            active |= bits[i]
            return state[i]

        def ask(q):
            nonlocal active
            group = owner[q]
            if group is not current:
                if group is None or group[0] & masks[q]:
                    outer = active
                    active = 0
                    answers[q] = compute(q, read, ask)
                    masks[q] = active
                    active = outer
                owner[q] = current
            # A child contributes all its reads, including on a cache hit.
            active |= masks[q]
            return answers[q]

        # Roots do not need to update a parent's accumulator.
        try:
            out = []
            for q in requests:
                group = owner[q]
                if group is not current:
                    if group is None or group[0] & masks[q]:
                        active = 0
                        answers[q] = compute(q, read, ask)
                        masks[q] = active
                        known |= active
                    owner[q] = current
                out.append(answers[q])
            self.known = known
            return tuple(out)
        finally:
            ask = None
