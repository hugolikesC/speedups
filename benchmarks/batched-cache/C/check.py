"""Black-box checks for the batch-scratch policy, including the LRU boundary."""

from collections import Counter, OrderedDict
import gc
from itertools import product
from random import Random
from weakref import ref

if __package__:
    from .candidate import run
else:
    from candidate import run


def answer(name):
    # Include legitimate false-valued results in each round of checks.
    raw = name.encode("utf-8", "surrogatepass")
    number = sum(raw)
    return (None, 0, "", b"", name.upper(), raw, -number)[number % 7]


def audit(rows, capacity):
    calls, history = [], []
    shared, resident = [], OrderedDict()
    step = 0

    def evaluate(name):
        calls.append(name)
        return answer(name)

    def source():
        for i, row in enumerate(rows):
            assert step == i, "advanced the input before delivering this batch"
            shared[:] = row
            yield shared
        assert step == len(rows), "read past the last batch before yielding it"

    outputs = run(evaluate, source(), capacity)
    assert iter(outputs) is outputs
    assert not calls
    for row in rows:
        missing = set(row).difference(resident)
        expected = [answer(name) for name in row]
        out = next(outputs)
        assert shared == row and all(x is y for x, y in zip(shared, row))
        assert type(out) is list and out is not shared and out == expected
        assert all(type(x) is type(y) for x, y in zip(out, expected))
        assert Counter(calls) == Counter(missing), "extra or omitted evaluations"
        calls.clear()

        # Simulate ordinary LRU to obtain the next boundary. Within a batch
        # a miss depends on the entry state alone.
        for name in row:
            resident[name] = None
            resident.move_to_end(name)
            if len(resident) > capacity:
                resident.popitem(last=False)

        shared[:] = ["changed input"]
        marker = f"changed output {step}"
        out[:] = [marker]
        history.append((out, marker))
        step += 1

    end = object()
    assert next(outputs, end) is end and not calls
    assert all(out == [marker] for out, marker in history)


def check_boundaries():
    # Evict each possible number of old entries and query the former
    # residents together. Their miss set exposes the eviction order.
    for k in (1, 2, 3, 7, 16, 64):
        names = [f"old-{i}" for i in range(k)]
        extra = [f"new-{i}" for i in range(k)]
        fresh = [f"probe-{i}" for i in range(k)]
        for shift in range(k + 1):
            probe = fresh[:shift]
            audit([names, names[::2] * 4, [], probe, names + probe], k)
            audit([names, (names + extra)[::-1] * 20, probe, names + extra + probe], k)
        # Both orientations, including a reverse scan with fewer than K
        # distinct requests and untouched entries inherited from an old batch.
        audit([names, names[:1] * (k + 40), extra[:1], names, extra], k)


def check_release():
    # After delivery, only the caller should own these two mutable lists.
    class Marker:
        pass

    batches = [[], ["a"], ["a", "b"], ["c", "b"] * 80, ["d"] * 5]
    outputs = run(answer, iter(batches), 3)
    for i in range(len(batches)):
        result = next(outputs)
        token = Marker()
        witness = ref(token)
        batches[i][:] = [token]
        result[:] = [token]
        batches[i] = []
        del token, result
        gc.collect()
        assert witness() is None, "retained a delivered list"


def main():
    check_release()
    audit([], 1)
    audit([[], [], []], 16)
    audit([["a", "b"], ["c", "a"], ["c", "b", "a", "c"]], 2)
    tiny = [list(t) for m in range(4) for t in product(("", "x", "y"), repeat=m)]
    for k in (1, 2, 3):
        for left in tiny:
            for right in tiny:
                audit([left, right, ["", "x", "y"]], k)
    check_boundaries()

    rng = Random(482)
    names = ["", "a", "A", "é", "e\u0301", "x\x00y", "❄"] + [f"asset-{i}" for i in range(180)]
    for k in (1, 4, 16, 64, 256):
        rows = []
        for _ in range(100):
            width = rng.choice((0, 1, 2, 7, 15, 16, 17, 31, 32, 33, 48, 64, 65, 129))
            pool = names[:rng.choice((1, 5, 24, 187))]
            rows.append([rng.choice(pool).encode().decode() for _ in range(width)])
        audit(rows, k)
    print("Batch values, call counts, list reuse and LRU boundaries passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
