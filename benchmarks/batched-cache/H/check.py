"""Controls for the probe. These programs are test inputs, never timed."""
from collections import OrderedDict
from itertools import chain

from probe import audit


def _ordered(evaluate, batches, max_entries):
    cache = OrderedDict()

    def process(batch):
        out = []
        for key in batch:
            if key in cache:
                cache.move_to_end(key)
            else:
                if len(cache) == max_entries:
                    cache.popitem(last=False)
                cache[key] = evaluate(key)
            out.append(cache[key])
        return out

    return map(process, batches)


def _scratch(evaluate, batches, max_entries):
    # Evaluate new IDs in reverse order. The last K distinct requests in the
    # combined history determine the boundary, independent of evaluation order.
    cache = {}
    for batch in batches:
        work = cache.copy()
        for key in reversed(batch):
            if key not in work:
                work[key] = evaluate(key)
        out = [work[key] for key in batch]
        newest = list(dict.fromkeys(reversed(list(cache) + batch)))[:max_entries]
        cache = {key: work[key] for key in reversed(newest)}
        del batch, work, newest
        yield out


def _primed(evaluate, batches, max_entries):
    it = _ordered(evaluate, batches, max_entries)
    first = next(it, None)
    return iter(()) if first is None else chain((first,), it)


def _ahead(evaluate, batches, max_entries):
    items = _ordered(evaluate, batches, max_entries)
    current = next(items, None)
    while current is not None:
        upcoming = next(items, None)  # Fault: crosses the boundary before yield.
        yield current
        current = upcoming


def _first_touch(evaluate, batches, max_entries):
    # The results use all available scratch, but eviction ignores later touches.
    memo = {}
    for batch in batches:
        for key in dict.fromkeys(batch):
            if key in memo:
                memo[key] = memo.pop(key)
            else:
                memo[key] = evaluate(key)
        out = [memo[key] for key in batch]
        while len(memo) > max_entries:
            del memo[next(iter(memo))]
        yield out


def _fault(kind):
    persistent = OrderedDict()

    def run(evaluate, batches, max_entries):
        capacity = max_entries + int(kind == "oversize")
        cache = persistent if kind == "carry" else OrderedDict()
        shared = []
        previous = None
        idle = 0
        if kind == "eager":
            batches = list(batches)
        for batch in batches:
            if kind == "alias":
                yield batch
                continue
            if kind == "edit previous" and previous is not None:
                previous.append("corrupted")
            if kind == "edit input":
                batch.reverse()
            if kind == "unknown":
                evaluate("unrequested")
            if kind == "extra":
                for key in batch[:1]:
                    evaluate(key)
            idle = 0 if batch else idle + 1
            if kind == "expire" and idle == 256:
                cache.clear()
            out = []
            for key in batch:
                hit = key in cache
                if kind == "falsey":
                    hit = bool(cache.get(key))
                if hit:
                    if kind != "fifo":
                        cache.move_to_end(key)
                    value = cache[key]
                else:
                    value = None if kind == "guess" and not key else evaluate(key)
                    cache[key] = value
                    if len(cache) > capacity:
                        cache.popitem(last=False)
                out.append(False if kind == "bool" and value == 0 else value)
            if kind == "shared":
                shared[:] = out
                out = shared
            if kind == "tuple":
                out = tuple(out)
            if kind == "reverse":
                out.reverse()
            if kind == "spill" and len(batch) > 512:
                cache.clear()
            previous = out
            yield out
            if kind == "post-edit":
                batch.clear()
        if kind == "tail":
            yield []
        if kind == "late":
            evaluate("late")

    return run


def _late_commit(evaluate, batches, max_entries):
    # Fault: the caller may have refilled the batch when execution resumes.
    cache = {}
    for batch in batches:
        work = cache.copy()
        for key in batch:
            if key not in work:
                work[key] = evaluate(key)
        yield [work[key] for key in batch]
        for key in batch:
            if key in work:
                cache.pop(key, None)
                cache[key] = work[key]
                if len(cache) > max_entries:
                    del cache[next(iter(cache))]


def _borrowed(evaluate, batches, max_entries):
    # Fault: the result itself becomes backing storage for future hits.
    cache = OrderedDict()
    for batch in batches:
        out = []
        for key in batch:
            saved = cache.pop(key, None)
            if saved is None or saved[1] >= len(saved[0]):
                value = evaluate(key)
            else:
                buf, i = saved
                value = buf[i]
            cache[key] = out, len(out)
            out.append(value)
            if len(cache) > max_entries:
                cache.popitem(last=False)
        yield out


def _reject(label, run, reason):
    try:
        audit(run)
    except AssertionError as exc:
        if reason not in str(exc):
            raise AssertionError(f"{label} failed for an unexpected reason, {exc}") from exc
        return
    raise AssertionError(f"accepted the broken {label} program")


def main():
    strict = audit(_ordered)
    scratch = audit(_scratch)
    primed = audit(_primed)
    assert strict["ok"] and scratch["ok"] and primed["ok"]
    assert strict["matches_lru_trace"] and not scratch["matches_lru_trace"]
    assert strict["calls"] == strict["lru_calls"] == scratch["lru_calls"]
    assert scratch["calls"] == strict["min_calls"] < strict["calls"]
    assert primed["primed_runs"] and not strict["primed_runs"]
    assert primed["calls"] == strict["calls"]
    faults = {
        "eager": "read future input", "alias": "output aliases",
        "edit previous": "caller buffer changed", "edit input": "caller buffer changed",
        "shared": "output aliases", "falsey": "exceed LRU", "extra": "exceed LRU",
        "guess": "skipped an ID", "oversize": "skipped an ID", "carry": "skipped an ID",
        "fifo": "LRU", "expire": "exceed LRU", "bool": "wrong result or type",
        "reverse": "wrong result or type", "tuple": "wrong list type",
        "unknown": "unrequested ID", "late": "after the last output", "tail": "extra output",
        "spill": "exceed LRU", "post-edit": "caller buffer changed",
    }
    for kind, reason in faults.items():
        _reject(kind, _fault(kind), reason)
    _reject("borrowed", _borrowed, "exceed LRU")
    _reject("late commit", _late_commit, "exceed LRU")
    _reject("first touch", _first_touch, "exceed LRU")
    _reject("one ahead", _ahead, "read future input")
    _reject("truncated", lambda e, b, k: iter(()), "missing output")
    _reject("not an iterator", lambda e, b, k: [], "one-pass iterator")
    print(f"Accepted 3 controls and rejected {len(faults) + 6} broken programs")
    print(f"Per control, {strict['runs']} cold runs, {strict['batches']} batches,"
          f" {strict['requests']} requests")
    print(f"Calls with full batch reuse {scratch['calls']}, ordered LRU {strict['calls']}")


if __name__ == "__main__":
    main()
