"""Compare the callback and direct canvas to a separate forward renderer."""
import random

from workload import cases, special


def require(ok, name):
    if not ok:
        raise AssertionError(name)


def valid(i, v):
    if i < 512 and v is None:
        return True
    limit = 16 if i < 512 else 1 << 24 if i < 544 else 4 if i == 546 else 2
    return type(v) is int and 0 <= v < limit


def reference(data):
    # Scatter each source pixel forward. Filter only after display rotation.
    theme, show, turns, mirror = data[544:]
    palette = data[512 + 16 * theme:528 + 16 * theme]
    source = []
    screen = [None] * 256
    for i in range(256):
        ink = data[256 + i] if show and data[256 + i] is not None else data[i]
        color = None if ink is None else palette[ink]
        source.append(color)
        y, x = divmod(i, 16)
        if mirror:
            x = 15 - x
        for _ in range(turns):
            x, y = 15 - y, x
        screen[y * 16 + x] = color
    flat = [palette[0] if x is None else x for x in screen]
    thumb = []
    for row in range(0, 16, 2):
        for col in range(0, 16, 2):
            i = row * 16 + col
            block = flat[i:i + 2] + flat[i + 16:i + 18]
            rgb = 0
            for shift in (0, 8, 16):
                total = sum((x >> shift) & 255 for x in block)
                rgb += ((total + 2) // 4) << shift
            thumb.append(rgb)
    return (*palette, *source, *screen, *thumb)


class Memo:
    """One recursive memo per input frame, checking all live dependencies."""

    def __init__(self, state, compute):
        self.state = state
        self.compute = compute
        self.cache = {}
        self.depth = {}

    def read(self, i):
        require(type(i) is int and 0 <= i < len(self.state), "input index")
        return self.state[i]

    def ask(self, q):
        if q not in self.cache:
            height = 1

            def child(p):
                nonlocal height
                require(type(p) is int and 0 <= p < q, "question order")
                result = self.ask(p)
                height = max(height, self.depth[p] + 1)
                return result

            value = self.compute(q, self.read, child)
            require(value is None or type(value) is int and 0 <= value < 1 << 24, "RGB type")
            require(height <= 24, "depth")
            self.cache[q] = value
            self.depth[q] = height
        return self.cache[q]


def apply(canvas, edits, page, expected):
    sent = edits.copy()
    answer = canvas.apply(sent, page)
    require(sent == edits, "mutated caller edits")
    sent.clear()
    require(type(answer) is tuple and answer == expected and
            all(type(x) is type(y) for x, y in zip(answer, expected)), "direct result")
    return answer


def full(canvas, expected):
    for start in range(0, 592, 200):
        page = tuple(range(start, min(start + 200, 592)))
        apply(canvas, {}, page, expected[start:start + 200])


def replay(sample):
    require(type(sample) is tuple and len(sample) == 4, "sample")
    initial, count, compute, frames = sample
    require(type(initial) is tuple and len(initial) == 548 and
            all(valid(i, v) for i, v in enumerate(initial)), "initial state")
    require(type(count) is int and count == 592 and callable(compute), "questions")
    require(type(frames) is list and 60 <= len(frames) <= 160, "frames")
    state = list(initial)
    live = special(initial, count, compute)
    separate = special(initial, count, compute)
    answers = []
    reached = total = empty = depth = changed = compared = 0
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "frame pair")
        edits, page = frame
        require(type(edits) is dict and type(page) is tuple and len(page) <= 200, "page")
        require(all(type(q) is int and 0 <= q < count for q in page), "request ID")
        for k, v in edits.items():
            require(type(k) is int and 0 <= k < len(initial) and valid(k, v), "replacement")
            state[k] = v
        memo = Memo(state, compute)
        expected = tuple(map(memo.ask, page))
        total += len(page)
        empty += not page
        reached += len(memo.cache)
        depth = max(depth, max(memo.depth.values(), default=0))
        result = apply(live, edits, page, expected)
        if 546 in edits or 547 in edits:
            compared += len(result)
            changed += sum(x != y for x, y in zip(result, answers[-1]))
        answers.append(result)

        # Exercise every question separately from the requested traversal.
        all_values = reference(state)
        require(tuple(map(memo.ask, range(count))) == all_values, "forward renderer")
        apply(separate, edits, (), ())
        full(separate, all_values)
    require(2000 <= total <= 20000 and reached <= 80000, "question volume")
    for start in range(0, len(frames) - 1, 14):
        a = answers[start:start + 15]
        require(a[3] == a[11] and a[4] == a[10] == a[12] and
                a[5] == a[9] == a[13] == a[14] and a[6] == a[8], "undo sequence")
        require(a[3][-4] == a[3][-3], "magnifier placement")
    return len(frames), empty, total, reached, depth, changed, compared


def probes(sample):
    initial, count, compute, _ = sample
    # Source (1,4) maps to display (11,14) after reflection and one turn.
    palette = (0, 0x00ff00, 0xff0000, 0x0000ff) + (0,) * 12
    blank = (None,) * 512 + palette * 2 + (0, 1, 1, 1)
    canvas = special(blank, count, compute)
    points = (81, 507, 589)
    red, blue = 0xff0000, 0x0000ff
    old = apply(canvas, {65: 1, 321: 2}, points, (red, red, 0x400000))
    apply(canvas, {65: 3}, (), ())
    apply(canvas, {545: 0}, points, (blue, blue, 0x000040))
    apply(canvas, {512: 0xffffff}, points, (blue, blue, 0xbfbfff))
    apply(canvas, {545: 1}, points, (red, red, 0xffbfbf))
    apply(canvas, {321: None}, points, (blue, blue, 0xbfbfff))
    apply(canvas, {65: 0}, (81, 81), (0xffffff, 0xffffff))
    apply(canvas, {527: 17}, (15,), (17,))
    apply(canvas, {65: None}, (81,), (None,))
    require(old == (red, red, 0x400000), "retained answer")

    state = list(initial)
    canvas = special(initial, count, compute)
    for mode in range(32):
        controls = (mode // 16, mode // 8 % 2, mode // 2 % 4, mode % 2)
        state[544:] = controls
        apply(canvas, dict(enumerate(controls, 544)), (), ())
        expected = reference(state)
        full(canvas, expected)
        memo = Memo(state, compute)
        require(tuple(map(memo.ask, range(count))) == expected, "selector combination")


def main():
    before = random.getstate()
    print("seed frames empty requests reached depth transformed_changes compared")
    for seed in (1, 2):
        samples = cases(seed)
        require(type(samples) is dict and list(samples) == ["icon-preview-edits"], "one case")
        sample = samples["icon-preview-edits"]
        stats = replay(sample)
        probes(sample)
        again = cases(seed)["icon-preview-edits"]
        require(sample[:2] == again[:2] and sample[3] == again[3], "determinism")
        print(seed, *stats)
    require(before == random.getstate(), "global RNG changed")


if __name__ == "__main__":
    main()
