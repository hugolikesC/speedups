"""Independent rectangle and pixel-strip references for the two scene queries."""
from collections import Counter

if __package__:
    from .workload import cases
else:
    from workload import cases


def _canvas(state):
    empty = (None,) * 4

    def bounds(boxes, pad):
        boxes = [box for box in boxes if box != empty]
        if not boxes:
            return empty
        left, top, right, bottom = zip(*boxes)
        return min(left) - pad, min(top) - pad, max(right) + pad, max(bottom) + pad

    tabs, widgets, groups, forbidden = [], [], [], set()
    for base in range(0, 540, 45):
        shown, tab, x, y, pad = state[base:base + 5]
        tabs.append(tab if shown else None)
        if not shown:
            forbidden.update(range(base + 1, base + 45))
        for index in range(8):
            start = base + 5 + 5 * index
            active, dx, dy, w, h = state[start:start + 5]
            if index // 4 != tab or not shown:
                forbidden.update(range(start, start + 5))
                widgets.append(empty)
            elif not active:
                forbidden.update(range(start + 1, start + 5))
                widgets.append(empty)
            else:
                widgets.append((x + dx, y + dy, x + dx + w, y + dy + h))
        groups.append(bounds(widgets[-8:], pad))
    groups.append(bounds(groups, 0))
    result = tabs + [edge for rect in widgets + groups for edge in rect]
    for a, b, c, d in groups:
        result.extend((None, None) if a is None else (c - a, d - b))
    return result, forbidden


def _inspector(state):
    width, height, desired, x, y = state[:5]
    capacity = max(1, (width - 40) // 8)
    # One label per vertical pixel. Rows and headers span the viewport width.
    pixels, panels, rows, forbidden = [], [], [], set()
    row_sizes, panel_sizes = [], []
    for p, mode in enumerate(state[5:13]):
        start = len(pixels)
        panels.append(start if mode else None)
        if mode:
            pixels.extend([80 + p] * 24)
        for row in range(10 * p, 10 * p + 10):
            slot = 13 + 2 * row
            if mode != 2 or not state[slot]:
                rows.append(None)
                row_sizes.append(0)
                forbidden.add(slot + 1)
                if mode != 2:
                    forbidden.add(slot)
                continue
            rows.append(len(pixels))
            lines = 1 + (state[slot + 1] - 1) // capacity
            row_sizes.append(8 + 16 * lines)
            pixels.extend([row] * row_sizes[-1])
        panel_sizes.append(len(pixels) - start)
    scroll = min(max(0, desired), max(0, len(pixels) - height))
    view = pixels[scroll:scroll + height]
    counts = Counter(view)
    hit = view[y] if 0 <= x < width and 0 <= y < len(view) else None
    result = [capacity] + row_sizes + panel_sizes + [len(pixels), scroll]
    result.extend(None if t is None else t - scroll for t in panels + rows)
    result.extend(counts[i] for i in range(88))
    return result + [hit], forbidden


def _verify(state, count, compute, requests, reference):
    expected, forbidden = reference(state)
    assert len(expected) == count
    memo, depths = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(state) and i not in forbidden
        return state[i]

    def evaluate(q):
        assert type(q) is int and 0 <= q < count
        if q in memo:
            return memo[q]
        depth = 1

        def ask(p):
            nonlocal depth
            assert type(p) is int and 0 <= p < q
            value = evaluate(p)
            depth = max(depth, 1 + depths[p])  # Includes already memoized paths.
            return value

        result = compute(q, read, ask)
        assert result is None or (type(result) is int and abs(result) <= 10**18)
        assert result == expected[q], (q, result, expected[q])
        assert depth <= 24
        memo[q], depths[q] = result, depth
        return result

    assert tuple(map(evaluate, requests)) == tuple(expected[q] for q in requests)
    reached = memo.copy()
    peak = max(depths.values(), default=0)
    # Additional probes check inactive questions without inflating the counts.
    for q in reversed(range(count)):
        evaluate(q)
    del evaluate
    return reached, peak


def _check(sample, reference):
    assert type(sample) is tuple and len(sample) == 4
    initial, count, compute, frames = sample
    assert type(initial) is tuple and 60 <= len(initial) <= 800
    assert all(type(v) is int and abs(v) <= 10**18 for v in initial)
    assert type(count) is int and 150 <= count <= 2000 and callable(compute)
    assert type(frames) is list and 60 <= len(frames) <= 160
    state, previous = list(initial), {}
    total = pairs = deepest = shared = changed = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        edits, requests = frame
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 200
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(initial)
            assert type(v) is int and abs(v) <= 10**18
            state[i] = v
        current, depth = _verify(state, count, compute, requests, reference)
        common = previous.keys() & current.keys()
        shared += len(common)
        changed += sum(previous[q] != current[q] for q in common)
        total += len(requests)
        pairs += len(current)
        deepest = max(deepest, depth)
        previous = current
    assert 2_000 <= total <= 20_000
    return total, pairs, deepest, changed, shared


def _boundaries(data):
    initial, n, compute, _ = data["canvas-extent"]
    board = list(initial)
    board[::45] = [0] * 12
    _verify(board, n, compute, (444, 445, 446, 447), _canvas)
    # An empty group, then identical negative boxes on two tabs. The second
    # tab moves after selection, while the first tab must remain invisible.
    board[:45] = [1, 0, 0, 0, 0] + [0, 0, 0, 7, 5] * 8
    _verify(board, n, compute, (472, 473), _canvas)
    board[5:10] = board[25:30] = [1, -7, -5, 7, 5]
    for tab, x in ((0, -7), (1, -7), (1, 3)):
        board[1], board[26] = tab, x
        _verify(board, n, compute, (444, 446, 472), _canvas)
    board[27] = 6
    _verify(board, n, compute, (445, 447, 473), _canvas)

    initial, n, compute, _ = data["inspector-reflow"]
    page = list(initial)
    page[5:13] = [0] * 8
    _verify(page, n, compute, (89, 90, 267), _inspector)
    page[5] = 2
    page[13:33] = [1, 10, 1, 11] + [0, 1] * 8
    for x, y, scroll in ((0, 23, 0), (0, 24, 0), (119, 48, 0), (120, 24, 0),
                         (0, 50, 0), (-1, 32, -1), (0, 49, 999)):
        page[:5] = [120, 50, scroll, x, y]
        _verify(page, n, compute, (267, 90, 267), _inspector)


def check():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    references = {"canvas-extent": _canvas, "inspector-reflow": _inspector}
    for seed in (1, 2):
        data, replay = cases(seed), cases(seed)
        assert type(data) is dict and data.keys() == references.keys()
        for name, reference in references.items():
            sample = data[name]
            assert sample[:2] == replay[name][:2] and sample[3] == replay[name][3]
            total, pairs, depth, changed, shared = _check(sample, reference)
            print(f"seed {seed}  {name}  {total} requests  {pairs} reached pairs  "
                  f"depth {depth}  {changed}/{shared} shared answers changed")
        _boundaries(data)


if __name__ == "__main__":
    check()
