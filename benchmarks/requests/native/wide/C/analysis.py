"""Offline work counts for exact and two folded transitive read masks."""


def _exact(i):
    return i


def _modulo(i):
    return i & 1023


def _mixed(i):
    # The XOR offset advances by an odd step per aligned block.
    return (i ^ ((i >> 10) * 633)) & 1023


def _scalar(value):
    if value is None or type(value) is str or type(value) is bytes:
        return
    if type(value) is not int:
        raise TypeError("expected an exact scalar")
    if not -(10**18) <= value <= 10**18:
        raise ValueError("integer outside the input and answer range")


def _same(left, right):
    return type(left) is type(right) and left == right


class _Trial:
    """A fresh memo or one cached answer and mask per active question."""

    def __init__(self, name, bucket, inputs, compute):
        self.name = name
        self.bucket = bucket
        self.inputs = inputs
        self.compute = compute
        self.table = {}
        self.active = 0
        self.calls = self.reads = self.asks = 0
        self.root_hits = self.nested_hits = 0
        self.change_bits = self.invalidations = self.read_bits = 0

    def read(self, i):
        self.reads += 1
        if self.bucket is not None:
            self.active |= 1 << self.bucket(i)
        return self.inputs[i]

    def ask(self, q):
        self.asks += 1
        value, bits = self.lookup(q, True)
        self.active |= bits  # Also inherit the mask on a hit.
        return value

    def lookup(self, q, nested):
        self.touched.add(q)
        entry = self.table.get(q)
        if entry is not None:
            if nested:
                self.nested_hits += 1
            else:
                self.root_hits += 1
            return entry

        self.called.add(q)
        if nested:
            self.nested_calls.add(q)
        self.calls += 1
        outer = self.active
        self.active = 0
        value = self.compute(q, self.read, self.ask)
        _scalar(value)
        entry = value, self.active
        self.read_bits += self.active.bit_count()
        self.active = outer
        self.table[q] = entry
        return entry

    def frame(self, changed, requests):
        self.called = set()
        self.nested_calls = set()
        self.touched = set()
        self.dropped = set()
        if self.bucket is None:
            self.table.clear()
        elif changed:
            writes = 0
            for i in changed:
                writes |= 1 << self.bucket(i)
            self.change_bits += writes.bit_count()
            # Drop stale entries even on empty frames. This has the same
            # body misses as checking for any intervening write on demand.
            self.dropped = {q for q, (_, bits) in self.table.items() if bits & writes}
            for q in self.dropped:
                del self.table[q]
            self.invalidations += len(self.dropped)
        return tuple(self.lookup(q, False)[0] for q in requests)

    def verify(self, direct, expected, actual, frame):
        if type(actual) is not tuple or len(expected) != len(actual):
            raise AssertionError(f"{self.name} reply shape at frame {frame}")
        for pos, value in enumerate(actual):
            if not _same(value, expected[pos]):
                raise AssertionError(f"{self.name} mismatch at frame {frame}, request {pos}")
        for q in self.touched:
            if q not in direct.table or not _same(self.table[q][0], direct.table[q][0]):
                raise AssertionError(f"{self.name} mismatch at frame {frame}, question {q}")

    def totals(self):
        out = dict(calls=self.calls, reads=self.reads, asks=self.asks,
                   root_hits=self.root_hits, nested_hits=self.nested_hits)
        if self.bucket is not None:
            out.update(change_bits=self.change_bits, invalidations=self.invalidations,
                       read_bits=self.read_bits)
        return {self.name + "_" + key: value for key, value in out.items()}


def _compare(exact, folded, counts, frame):
    # Folding can only remove cache entries earlier. Every exact miss must
    # still run. An exact hit can hide only an intact, already known subtree.
    if not (exact.called <= folded.called and folded.table.keys() <= exact.table.keys()):
        raise AssertionError(f"{folded.name} coverage at frame {frame}")
    prefix = folded.name + "_"
    extra = folded.called - exact.called
    counts[prefix + "extra_calls"] += len(extra)
    counts[prefix + "extra_nested"] += len(extra & folded.nested_calls)
    counts[prefix + "collision_invalidations"] += len(folded.dropped - exact.dropped)
    # Count compressed input references on the SAME bodies for both folds.
    counts[prefix + "dependency_merges"] += sum(
        exact.table[q][1].bit_count() - folded.table[q][1].bit_count()
        for q in exact.called
    )
    return extra


def describe(sample) -> dict[str, int]:
    """Run one fresh memo and three independent mask policies on a valid sample.

    All counts are logical work, with no timing or native extension involved.
    """
    initial, count, compute, frames = sample
    inputs = list(initial)
    for value in inputs:
        _scalar(value)
    direct = _Trial("direct", None, inputs, compute)
    exact = _Trial("exact", _exact, inputs, compute)
    modulo = _Trial("modulo", _modulo, inputs, compute)
    mixed = _Trial("mixed", _mixed, inputs, compute)
    out = dict(inputs=len(inputs), questions=count, frames=0, requests=0,
               empty_frames=0, edit_slots=0, effective_edits=0, effective_frames=0,
               empty_effective_frames=0, checked_positions=0,
               modulo_extra_calls=0, mixed_extra_calls=0, shared_extra_calls=0,
               modulo_extra_nested=0, mixed_extra_nested=0,
               modulo_collision_invalidations=0, mixed_collision_invalidations=0,
               modulo_dependency_merges=0, mixed_dependency_merges=0)

    for index, (edits, requests) in enumerate(frames):
        changed = []
        for i, value in edits.items():
            _scalar(value)
            if not _same(inputs[i], value):
                inputs[i] = value
                changed.append(i)
        out["frames"] += 1
        out["requests"] += len(requests)
        out["empty_frames"] += not requests
        out["edit_slots"] += len(edits)
        out["effective_edits"] += len(changed)
        out["effective_frames"] += bool(changed)
        out["empty_effective_frames"] += bool(changed) and not requests

        expected = direct.frame(changed, requests)
        for trial in (exact, modulo, mixed):
            actual = trial.frame(changed, requests)
            trial.verify(direct, expected, actual, index)
            out["checked_positions"] += len(actual)

        # Compare frame/question pairs. An evicted but never demanded
        # entry contributes no extra calls, even if several edits alias it.
        mod_extra = _compare(exact, modulo, out, index)
        mix_extra = _compare(exact, mixed, out, index)
        out["shared_extra_calls"] += len(mod_extra & mix_extra)

    for trial in (direct, exact, modulo, mixed):
        out.update(trial.totals())
    return out
