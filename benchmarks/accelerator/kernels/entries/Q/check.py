"""Bounded comparisons with fresh evaluation and stable full sorting."""

from random import Random

import kernel


def replay(score, post, initial, k, capacity, frames):
    state = None if initial is None else initial.copy()
    supplied = None if state is None else state.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == state
    if supplied is not None:
        supplied.clear()  # A caller may reuse its own original dictionary.
    saved = []
    count = 0
    for number, (items, changes) in enumerate(frames):
        before = (tuple(list(items)), changes.copy())
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        wanted = values
        if k is not None:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            wanted = tuple(order[:k])
        answer = engine.apply(items, changes)
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        assert answer == wanted, (number, k, capacity, answer, wanted)
        assert before == (items, changes)
        saved.append((answer, wanted))
        count += len(items)
    assert all(answer == wanted for answer, wanted in saved)
    return count


def hand():
    def score(x, read):
        if x < 0:
            return -x
        return x + read("second" if read("gate") else "first")

    initial = {"first": 2, "second": 9, "gate": 0}
    items = (1, 4, 4, -7, 2)
    mapped = kernel.make(score, lambda v: v // 3, initial, None, 5)
    ranked = kernel.make(score, lambda v: v // 3, initial, 3, 5)
    one = mapped.apply(items, {})
    assert one == (1, 2, 2, 2, 1)
    assert ranked.apply(items, {}) == (1, 2, 3)
    assert mapped.apply(items, {"second": 11}) == one
    assert ranked.apply(items, {"second": 11}) == (1, 2, 3)
    assert mapped.apply(items, {"gate": 1}) == (4, 5, 5, 2, 4)
    assert ranked.apply(items, {"gate": 1}) == (1, 2, 0)
    assert one == (1, 2, 2, 2, 1)
    return 30


def watched(x, read):
    if x % 13 == 0:
        return -x
    group = x % 23
    name = "rate" + str((group + read("route" + str(group))) % 23)
    value = read(name)
    if value % 4 == 0:
        value += read("bias" + str(group % 5))
    return x * value - read(name)


def varying(seed):
    rng = Random(seed)
    names = tuple(kind + str(i) for kind, n in (("route", 23), ("rate", 23), ("bias", 5))
                  for i in range(n))
    initial = {name: rng.randrange(-7, 8) for name in names}
    domain = tuple(range(-24, 35)) + (2**271, -2**193, 2**127 + 3)
    frames = []
    for turn in range(18):
        if turn and turn % 4 == 0:
            items = frames[-1][0]
        else:
            items = tuple(rng.choice(domain) for _ in range(rng.randrange(11, 41)))
        size = (0, 1, 2, 7, len(names))[turn % 5]
        changes = {name: rng.choice(domain) for name in rng.sample(names, size)}
        frames.append((items, changes))
    count = 0
    for capacity in (0, 1, 8, 64, 2**90):
        for k in (None, 1, 5, 11):
            for use_fields in (True, False):
                if use_fields:
                    score, initial_state = watched, initial
                else:
                    score, initial_state = lambda x: -x * x + 9, None
                stream = [(items, changes if use_fields else {}) for items, changes in frames]
                if k is None:
                    stream[12:12] = [((), {}), ((), {}), ((0, -2**151), {})]
                post = (lambda y: y // 3) if seed == 1 else (lambda y: (y % 7) - 3)
                count += replay(score, post, initial_state, k, capacity, stream)
    return count


def stable():
    items = tuple(range(96)) + tuple(range(32))
    initial = {str(i): 300 - 2 * i for i in range(100)}
    initial["switch"] = 0
    initial["alternative"] = -5

    def score(x, read):
        if x == 4 and read("switch"):
            return read("alternative")
        return read(str(x))

    reverse = items[::-1]
    insert = (96, 97, 96) + items
    shorter = items[11:]
    frames = [
        (items, {}), (items, {"90": -6}), (items, {"91": -9}),
        (items, {"7": 299}), (items, {"84": 1000}), (items, {"90": -6}),
        (reverse, {"0": 303, "switch": 1}),
        (items, {"alternative": 1001, "0": 1002}),
        (insert, {"96": 2**231, "28": 2**153}),
        (items, {"97": -2**183, "switch": 0}),
        (shorter, {"1": -90, "4": -10}),
        (items, {"2": -100}),
        (items, {str(i): -500 for i in range(40)}),
        (items, {str(i): 10 for i in range(96)}),
        (items, {"90": 9, "0": 8, "2": 12}),
        (reverse, {"1": 9}), (reverse, {"1": 10}), (reverse, {}),
        (reverse, {"3": 11}), (reverse, {"4": 8}),
        (items, {str(i): -100 for i in range(96)}),
        (reverse, {"12": 2**171}), (reverse, {"12": 2**171 + 1}),
        (shorter, {}), (shorter, {"4": 900}), (items, {"switch": 1}),
    ]
    return sum(replay(score, lambda v: v // 4, initial, k, len(items), frames)
               for k in (None, 1, 7, 47))


def drifting(seed):
    rng = Random(seed)
    order = tuple(rng.sample(range(64), 64))
    fields = {str(x): 1 + x % 3 for x in order}
    fields["bonus"] = 90

    def score(x, read):
        value = read(str(x))
        if value == 0:
            return read("bonus")
        return value

    # First the bonus is unused. Then it becomes a live dependency.
    frames = [(order, {}), (order, {"bonus": 200}), (order, {"bonus": 100}),
              (order, {"3": 0}), (order, {"bonus": -3})]
    for step in range(21):
        changes = {str(rng.randrange(64)): rng.randrange(-2, 5)}
        if step % 3 == 0:
            changes["bonus"] = rng.randrange(-5, 10)
        if step % 6 == 1:
            items = order[3:] + order[:3]
        elif step % 6 == 3:
            items = order + order[:3]
        elif step % 6 == 5:
            items = order[5:]
        else:
            items = order
        frames.append((items, changes))
    return sum(replay(score, lambda y: y, fields, k, 64, frames)
               for k in (None, 6))


def reserve():
    items = tuple(range(128))
    initial = {str(i): 128 - i for i in items}
    frames = [(items, changes) for changes in
              ({}, {"127": -1}, {"126": -2}, {"125": -3}, {"127": 200})]
    frames += [(items[::-1], {"1": 128}), (items, {"30": 128}),
               (items, {str(i): -4 for i in range(16)})]
    return replay(lambda x, read: read(str(x)), lambda x: x, initial, 8, 128, frames)


def main():
    count = hand() + varying(1) + varying(2) + stable() + reserve()
    count += drifting(1) + drifting(2)
    empty = [((), {}), ((-1, 3, -1), {}), ((), {})]
    count += replay(lambda x, read: x, abs, {}, None, 1, empty)
    count += replay(abs, lambda x: -x, None, 4, 4, [((2, -2, 1, 1), {})])
    unique = tuple(range(32))
    phases = [unique, unique, unique[::-1], unique, (99,) + unique,
              unique[2:], unique[2:], (), unique, unique[::-1]]
    count += replay(abs, lambda x: x // 3, None, None, 32, [(xs, {}) for xs in phases])
    count += replay(abs, lambda x: x // 3, None, 4, 32, [(xs, {}) for xs in phases if xs])
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
