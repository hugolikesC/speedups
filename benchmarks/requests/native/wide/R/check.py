"""Compare the handbook specialist with fresh recursive evaluation."""
import random

from workload import cases, special


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def slot(i, value):
    if i < 6:
        return type(value) is str and len(value) <= 48
    field = (i - 6) % 25
    expected = bytes if field % 4 == 2 else str
    return value is None or (type(value) is expected and len(value) <= 192)


def equal(actual, expected, context):
    require(type(actual) is tuple and len(actual) == len(expected), ("result size", context))
    for k, (a, b) in enumerate(zip(actual, expected)):
        require(type(a) is type(b) and a == b, ("answer", context, k, a, b))


def reference(state, count, compute, page, reads=None):
    memo, heights = {}, {}

    def read(i):
        require(type(i) is int and 0 <= i < len(state), ("input", i))
        if reads is not None:
            reads.add(i)
        return state[i]

    def visit(q):
        if q in memo:
            return memo[q]
        height = 1

        def ask(p):
            nonlocal height
            require(type(p) is int and 0 <= p < q, ("dependency", q, p))
            answer = visit(p)
            height = max(height, 1 + heights[p])
            return answer

        result = compute(q, read, ask)
        valid = (result is None or type(result) is int and abs(result) <= 10**18
                 or type(result) in (str, bytes) and len(result) <= 2048)
        require(valid and height <= 24, ("scalar or depth", q))
        memo[q], heights[q] = result, height
        return result

    require(all(type(q) is int and 0 <= q < count for q in page), "page")
    expected = tuple(map(visit, page))
    return expected, set(memo), max(heights.values(), default=0)


def audit(sample):
    initial, count, compute, frames = sample
    require(type(initial) is tuple and len(initial) == 12006, "initial")
    require(all(slot(i, v) for i, v in enumerate(initial)), "slot type")
    require(type(count) is int and count == 13446 and callable(compute), "count")
    require(type(frames) is list and 64 <= len(frames) <= 160, "frames")
    state, saved, seen, reads = list(initial), [], set(), set()
    main = special(initial, count, compute)
    other = special(initial, count, compute)
    total = reached = depth = 0
    for tick, frame in enumerate(frames):
        require(type(frame) is tuple and len(frame) == 2, "frame")
        edits, page = frame
        require(type(edits) is dict and type(page) is tuple and len(page) <= 256, "batch")
        for i, value in edits.items():
            require(type(i) is int and 0 <= i < len(state) and slot(i, value), ("edit", i))
            state[i] = value
        expected, active, height = reference(state, count, compute, page, reads)
        patch = edits.copy()
        reply = main.apply(patch, page)
        equal(reply, expected, tick)
        require(tuple(patch.items()) == tuple(edits.items()), "mutated edits")
        patch.clear()
        patch[0] = "changed by caller"
        saved.append((reply, expected))
        opposite = other.apply(dict(reversed(tuple(edits.items()))), page[::-1])
        equal(opposite, expected[::-1], ("reversed", tick))
        total += len(page)
        reached += len(active)
        seen.update(active)
        depth = max(depth, height)
    require(1800 <= total <= 20000 and reached <= 80000 and len(seen) == count, "coverage")
    for reply, expected in saved:
        equal(reply, expected, "retained")
    print(f"{total} requests, {reached} reached pairs, {len(seen)} distinct questions, "
          f"{len(reads)} distinct inputs read, depth {depth}")


def transitions(sample):
    initial, count, compute, _ = sample
    state = list(initial)
    state[0], state[3] = "Parent", "North"
    source, raw = "Start {app}", b"Try {app}"
    state[6:31] = [source] + [None] * 24
    state[7:9] = state[19:21] = [source, raw]
    desk = special(tuple(state), count, compute)

    def step(edits, example=None):
        # The first regional line, its section overview and a distant count.
        page = (10, 16, 22, 28, 28, 12018, 12019, 12020, 12021, count - 1) if example else ()
        for i, value in edits.items():
            state[i] = value
        expected = reference(state, count, compute, page)[0]
        equal(desk.apply(edits, page), expected, "transition")
        if example:
            equal(expected[:4], example, "manual example")

    step({}, (raw, raw, "import", "Try North"))
    step({20: None}, (None, raw, "parent", "Try North"))
    step({8: b"Go {app}"}, (None, b"Go {app}", "parent", "Go North"))
    step({21: source, 22: "Go {app}"}, ("Go {app}", "Go {app}", "replacement", "Go North"))
    step({3: "East"}, ("Go {app}", "Go {app}", "replacement", "Go East"))
    step({8: b""})  # An edit hidden by the replacement on a page with no requests.
    step({22: None}, (None, b"", "parent", ""))
    step({20: b"\xff"}, (b"\xff", b"\xff", "import", "\ufffd"))
    step({22: ""}, ("", "", "replacement", ""))
    step({6: "New {app}"}, (None, "New {app}", "source", "New East"))
    step({6: None}, (None, None, "missing", None))
    step({6: source, 22: None, 20: None, 9: source, 10: "Open {app}", 3: "West"},
         (None, "Open {app}", "parent", "Open West"))
    equal(desk.apply({}, (28,)), ("Open West",), "singleton")


def coverage(sample):
    """Make every import and every replacement reachable in two editions."""
    _, count, compute, _ = sample
    text = "{app}" + "x" * 187
    row = [text] + [text, text.encode(), text, text] * 6
    state = ["P" * 48] * 6 + row * 480
    desk = special(tuple(state), count, compute)
    reads = set()
    for phase in ("replacement", "import"):
        if phase == "import":
            clear = {i + 4 + j * 4: None for i in range(6, len(state), 25) for j in range(6)}
            for i in clear:
                state[i] = None
            equal(desk.apply(clear, ()), (), "background withdrawal")
        for start in range(0, count, 256):
            page = tuple(range(start, min(start + 256, count)))
            expected = reference(state, count, compute, page, reads)[0]
            equal(desk.apply({}, page), expected, phase)
        preview = desk.apply({}, (12006,))[0]
        require(len(preview) == 1887, "longest section")
    require(len(reads) == len(state), "unreachable input")


def main():
    before = random.getstate()
    for seed in (1, 2):
        data = cases(seed)
        require(type(data) is dict and list(data) == ["handbook-localization"], "case")
        sample = data["handbook-localization"]
        print(f"Seed {seed}  ", end="")
        audit(sample)
        transitions(sample)
        require(data == cases(seed), "generation or input ownership")
    coverage(sample)
    require(random.getstate() == before, "global random state changed")
    print("All checks passed")


if __name__ == "__main__":
    main()
