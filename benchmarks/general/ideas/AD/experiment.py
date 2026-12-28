"""Order-preserving selection from packed records. Run directly for work counts."""

from collections import Counter


PILOT = 256
BLOCK = 2048
ONE = b"\x01"


def boxed(data, stride, keys, cost):
    """Convert just the key to hashable bytes, then probe a small set."""
    wanted = set(keys)
    width = len(keys[0])
    view = memoryview(data)
    n = len(data) // stride
    cost["set_inputs"] += len(keys)
    cost["visits"] += n
    cost["boxes"] += n
    cost["key_bytes"] += n * width
    cost["peak"] = max(cost["peak"], width)
    for pos in range(0, len(data), stride):
        if bytes(view[pos:pos + width]) in wanted:
            yield pos


def direct(data, stride, keys, cost, start=0):
    """Exact in-place comparisons with no ID copies."""
    remaining = (len(data) - start) // stride
    cost["visits"] += remaining
    cost["exact"] += remaining
    for pos in range(start, len(data), stride):
        if data.startswith(keys, pos):
            yield pos


def _table(keys, column, cost):
    table = bytearray(256)
    for key in keys:
        table[key[column]] = 1
    cost["tables"] += 1
    cost["stores"] += len(keys)
    cost["peak"] = max(cost["peak"], 256)
    return table


def scalar(data, stride, keys, cost):
    """Apply the last-byte filter without rearranging the bytes."""
    column = len(keys[0]) - 1
    table = _table(keys, column, cost)
    cost["visits"] += len(data) // stride
    for pos in range(0, len(data), stride):
        if table[data[pos + column]]:
            cost["exact"] += 1
            if data.startswith(keys, pos):
                yield pos


def _project(data, stride, start, size, column, table, cost):
    stop = start + size * stride
    lane = data[start + column:stop:stride]
    flags = lane.translate(table)
    cost["tiles"] += 1
    cost["projected"] += len(lane)
    cost["peak"] = max(cost["peak"], 256 + len(lane) + len(flags))
    return flags, flags.count(ONE)


def screened(data, stride, keys, cost):
    """Project a bounded column, then verify only the surviving records."""
    if len(keys) > 8:
        yield from boxed(data, stride, keys, cost)
        return
    if len(data) < PILOT * stride:
        yield from direct(data, stride, keys, cost)
        return

    last = len(keys[0]) - 1
    for column in ((last, 0) if last else (0,)):
        table = _table(keys, column, cost)
        flags, hits = _project(data, stride, 0, PILOT, column, table, cost)
        if 16 * hits <= PILOT:
            break
        del flags, table
    else:
        yield from direct(data, stride, keys, cost)
        return

    start = 0
    while True:
        cost["visits"] += hits
        cost["exact"] += hits
        cost["find_span"] += len(flags)
        cost["finds"] += hits + 1
        i = flags.find(ONE)
        while i != -1:
            pos = start + i * stride
            if data.startswith(keys, pos):
                yield pos
            i = flags.find(ONE, i + 1)

        start += len(flags) * stride
        del flags
        if start == len(data):
            return
        size = min(BLOCK, (len(data) - start) // stride)
        flags, hits = _project(data, stride, start, size, column, table, cost)
        if 16 * hits > size:
            # This tile has not yet emitted anything. Retry from its first row.
            yield from direct(data, stride, keys, cost, start)
            return


def select(data, stride, keys, method=screened, cost=None):
    """Return owned copies of matching records, including repeated records."""
    if stride <= 0 or len(data) % stride:
        raise ValueError("incomplete record or invalid stride")
    if type(keys) is not tuple:
        raise TypeError("keys must be a tuple")
    if not keys or not data:
        return ()
    width = len(keys[0])
    if not 0 < width <= stride or any(
            type(k) is not bytes or len(k) != width for k in keys):
        raise ValueError("expected equal, nonempty byte keys within the stride")
    if cost is None:
        cost = Counter()
    cost["checked"] += len(keys)
    view = memoryview(data)
    offsets = method(data, stride, keys, cost)
    result = tuple(bytes(view[p:p + stride]) for p in offsets)
    cost["out"] += len(result)
    cost["out_bytes"] += stride * len(result)
    return result


def _frame(case, epoch):
    # Churn reassigns IDs every frame and replaces the namespace every other.
    def key(i):
        if case == "dense":
            i %= 4
        value = ((epoch // 2 + 1) << 32) + (257 * i + 5 * epoch) % 8192
        raw = value.to_bytes(16, "big")
        if case == "little":
            return raw[::-1]
        if case == "padded" or (case == "drift" and i >= PILOT):
            return raw[1:] + b"\x00"
        return raw

    data = bytearray()
    for i in range(8192):
        data.extend(key(i))
        data.extend(i.to_bytes(16, "little"))
    slots = range(64) if case == "wide" else (0, 1001, 3002, 8003)
    return data, tuple(key((i + 563 * epoch) % 8192) for i in slots)


def scratch_writes(cost):
    """Explicit temporary payload writes, including table zeroing and updates."""
    return (cost["key_bytes"] + 2 * cost["projected"]
            + 256 * cost["tables"] + cost["stores"])


def demo():
    methods = (boxed, direct, scalar, screened)
    fields = ("checked", "visits", "boxes", "key_bytes", "set_inputs", "exact", "tables",
              "stores", "tiles", "projected", "find_span", "finds", "peak",
              "out", "out_bytes")
    print("case rows method", *fields, "scratch_writes")
    for case in ("churn", "little", "padded", "drift", "dense", "wide"):
        costs = [Counter() for _ in methods]
        epochs = 4 if case == "churn" else 1
        for epoch in range(epochs):
            data, keys = _frame(case, epoch)
            reference = select(data, 32, keys, boxed, costs[0])
            for method, cost in zip(methods[1:], costs[1:]):
                result = select(data, 32, keys, method, cost)
                if result != reference:
                    raise AssertionError((case, epoch, method.__name__))
        for method, cost in zip(methods, costs):
            print(case, epochs * 8192, method.__name__, *(cost[f] for f in fields),
                  scratch_writes(cost))


if __name__ == "__main__":
    demo()
