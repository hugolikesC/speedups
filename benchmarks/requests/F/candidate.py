"""Exact incremental evaluation of conditional, acyclic scalar queries."""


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


def make(initial, count, compute):
    """Build an isolated query engine with no declared dependency graph."""
    return _Engine(initial, count, compute)
