"""Recursive reference and specialist checks for the checkout editor."""
from itertools import product

if __package__:
    from .workload import cases, special
else:
    from workload import cases, special


def _validate(i, value):
    assert type(i) is int and 0 <= i < 133
    if i == 0:
        assert value is None or (type(value) is int and 0 <= value < 12)
    elif i >= 97:
        assert type(value) is str and len(value) <= 2048
    else:
        field = (i - 1) % 8
        if field == 0:
            assert type(value) is str and value in ("ship", "pickup", "email")
        elif field == 2:
            assert type(value) is str and value in ("short", "region", "customs")
        elif field == 7:
            assert value is None or (type(value) is str and len(value) <= 2048)
        else:
            assert type(value) is int and value in (0, 1)


def _reference(data, compute, requests):
    memo, heights, reads = {}, {}, set()
    reused = 0

    def read(i):
        assert type(i) is int and 0 <= i < 97  # No visibility rule reads draft text.
        if i:
            start = 1 + 8 * ((i - 1) // 8)
            field = i - start
            if field in (1, 2, 3):
                assert data[start] == "ship"
            elif field == 4:
                assert data[start] == "pickup"
            elif field == 7:
                assert data[start + 5] == 1
        reads.add(i)
        return data[i]

    def get(q):
        assert type(q) is int and 0 <= q < 209
        if q in memo:
            return memo[q]
        height = 1

        def ask(p):
            nonlocal height, reused
            assert type(p) is int and 0 <= p < q
            reused += p in memo
            answer = get(p)
            height = max(height, heights[p] + 1)
            return answer

        result = compute(q, read, ask)
        if q == 192:
            assert type(result) is type(data[0]) and result == data[0]
        else:
            assert type(result) is int and result in (0, 1)
        assert height <= 24
        memo[q], heights[q] = result, height
        return result

    answers = tuple(map(get, requests))
    del get
    return answers, reads, len(memo), max(heights.values(), default=0), reused


def _same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))


def _play(sample):
    assert type(sample) is tuple and len(sample) == 4
    initial, count, compute, frames = sample
    assert type(initial) is tuple and len(initial) == 133
    assert type(count) is int and count == 209 and callable(compute)
    assert type(frames) is list and 60 <= len(frames) <= 160
    for i, value in enumerate(initial):
        _validate(i, value)
    subject = special(initial, count, compute)
    audit = special(initial, count, compute)
    inputs, retained, message = list(initial), [], {}
    total = reached = depth = shared = ignored = empty = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        edits, requests = frame
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 200
        was_selected = inputs[0]
        changed = set()
        for i, value in edits.items():
            _validate(i, value)
            if inputs[i] != value:
                changed.add(i)
            inputs[i] = value
        want, reads, pairs, height, hits = _reference(inputs, compute, requests)
        total += len(requests)
        reached += pairs
        depth = max(depth, height)
        shared += hits
        if not requests:
            empty += 1
        elif changed and changed.isdisjoint(reads):
            ignored += 1

        message.update(edits)
        got = subject.apply(message, requests)
        _same(got, want)
        assert tuple(message.items()) == tuple(edits.items())
        message.clear()
        retained.append((got, want))
        # Keep a second instance one step behind, then apply the edit with
        # no requests. Probe all its answers without inflating coverage.
        _same(audit.apply({}, (192,)), (was_selected,))
        _same(audit.apply(edits.copy(), ()), ())
        for page in (tuple(range(208, 8, -1)), tuple(range(8, -1, -1)) + (0, 192, 0)):
            _same(audit.apply({}, page), _reference(inputs, compute, page)[0])

    for got, want in retained:
        _same(got, want)
    assert 2_000 <= total <= 20_000 and reached <= 80_000
    assert empty and shared and ignored > len(frames) // 2
    return total, reached, depth, shared, ignored, empty


def _branches(sample):
    initial, count, compute, _ = sample
    engine = special(initial, count, compute)
    state = list(initial)
    active = tuple(range(208, 192, -1))

    def step(edits, requests):
        for i, v in edits.items():
            state[i] = v
        result = engine.apply(edits, requests)
        _same(result, _reference(state, compute, requests)[0])
        return result

    # Equal rows can point to different sources. Edit the inactive message
    # without a request, switch to it, reveal it and clear it again.
    step({0: None}, (192,) + active)
    row = ("ship", 0, "customs", 1, 0, 0, 0, None)
    both = {1 + 8 * p + j: v for p in (0, 11) for j, v in enumerate(row)}
    first = step({0: 0, **both}, active)
    step({96: "x" * 2048}, ())
    _same(step({0: 11}, active), first)
    _same(step({94: 1}, (205, 204, 205)), (1, 1, 1))
    _same(step({96: ""}, (205,)), (0,))
    _same(step({0: None}, active), (0,) * 16)
    _same(step({0: 0}, active), first)
    reopened = special(tuple(state), count, compute)
    _same(reopened.apply({}, (192,) + active), (0,) + first)

    # Exhaust the categorical choices and three message-presence cases.
    bit = (0, 1)
    choices = product(("ship", "pickup", "email"), bit, ("short", "region", "customs"),
                      bit, bit, bit, bit, (None, "", "parcel"))
    for j, controls in enumerate(choices):
        person = 11 if j % 2 else 0
        edits = dict(enumerate(controls, 1 + 8 * person))
        edits[0] = person
        local = tuple(range(person * 16, person * 16 + 16))
        step(edits, active + (192,) + local + (205, 205))


def check():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and list(data) == ["checkout-visibility"]
        sample = data["checkout-visibility"]
        replay = cases(seed)["checkout-visibility"]
        assert sample[:2] == replay[:2] and sample[3] == replay[3]
        total, reached, depth, shared, ignored, empty = _play(sample)
        print(f"seed {seed}  {total} requests  {reached} reached pairs  depth {depth}  "
              f"{shared} shared child calls  {ignored} unaffected pages  {empty} empty pages")
        _branches(sample)


if __name__ == "__main__":
    check()
