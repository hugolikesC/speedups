"""Compare demand-driven queries with two independent eager screen renderers."""

if __package__:
    from .workload import cases
else:
    from workload import cases


def _words(state, count):
    layers = [state[1 + i:1 + count * 3:3] for i in range(state[0] + 1)]
    return [next(word for word in row if word is not None) for row in zip(*layers[::-1])]


def _menu(state):
    words = _words(state, 30)
    extras = state[91:94]
    drinks = tuple(zip(state[94::2], state[95::2]))
    bands = [int(n > 0) + int(n >= 4) for _, n in drinks]
    pattern = ("$%d.%02d", "%d,%02d\u00a0$")[int(state[0] != 0)]
    expected = words + [pattern] + bands
    for i, (price, stock) in enumerate(drinks):
        for size, extra in zip(words[24:27], extras):
            title = f"{words[i]} · {size}"
            cents = price + extra
            money = f"${cents // 100}.{cents % 100:02d}"
            if state[0]:
                money = money[1:].replace(".", ",") + "\u00a0$"
            button = f"{words[28]} · {money}" if stock else words[27]
            speech = [title, button]
            if 1 <= stock <= 3 and words[29]:
                speech.append(words[29])
            expected.extend((title, money, button, ". ".join(speech)))
    return expected


def _rail(state):
    def clock(t):
        hour, minute = t // 60 % 24, t % 60
        if state[0] == 0:
            suffix = "PM" if hour >= 12 else "AM"
            return "%d:%02d %s" % ((hour + 11) % 12 + 1, minute, suffix)
        pattern = "%02d:%02d" if state[0] == 1 else "%02d h %02d"
        return pattern % (hour, minute)

    words = _words(state, 21)
    tracks = [words[17]] + [words[16] + " " + str(i) for i in range(1, 13)]
    expected = words + [("12h", ":", " h ")[state[0]]] + tracks[1:]
    for i in range(64, len(state), 4):
        dest, minute, track, delay = state[i:i + 4]
        title = clock(minute) + " · " + words[dest]
        if delay < 0:
            gate, status = None, words[20]
            speech = f"{title}. {status}"
        else:
            gate = tracks[track]
            status = words[18] if not delay else words[19] + " " + clock(minute + delay)
            speech = f"{title}. {gate}. {status}"
        expected.extend((title, gate, status, speech))
    return expected


def _scalar(x):
    return (x is None or (type(x) is int and abs(x) <= 10**18)
            or (type(x) in (str, bytes) and len(x) <= 2048))


def _frame(compute, state, requests, expected):
    memo, depth = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(state)
        return state[i]

    def answer(q):
        if q in memo:
            return memo[q]
        depth[q] = 1

        def ask(p):
            assert type(p) is int and 0 <= p < q
            value = answer(p)
            depth[q] = max(depth[q], 1 + depth[p])
            return value

        value = compute(q, read, ask)
        assert depth[q] <= 24 and _scalar(value)
        assert type(value) is type(expected[q]) and value == expected[q], (q, value, expected[q])
        memo[q] = value
        return value

    row = tuple(answer(q) for q in requests)
    reached = len(memo)
    # Exercise inactive questions too, after recording actual demand.
    for q in range(len(expected)):
        answer(q)
    return row, reached


def _check(sample, render):
    initial, count, compute, frames = sample
    assert type(initial) is tuple and 60 <= len(initial) <= 800 and all(map(_scalar, initial))
    assert type(count) is int and 150 <= count <= 2000 and callable(compute)
    assert type(frames) is list and 60 <= len(frames) <= 160
    state = list(initial)
    history, previous = [], {}
    total = reached = repeats = changes = 0
    for edits, requests in frames:
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 200
        assert all(type(q) is int and 0 <= q < count for q in requests)
        for i, value in edits.items():
            assert type(i) is int and 0 <= i < len(initial) and _scalar(value)
            state[i] = value
        expected = render(state)
        assert len(expected) == count
        row, pairs = _frame(compute, state, requests, expected)
        assert row == tuple(expected[q] for q in requests)
        history.append(row)
        total += len(row)
        reached += pairs
        for q, value in dict(zip(requests, row)).items():
            if q in previous:
                repeats += 1
                changes += type(value) is not type(previous[q]) or value != previous[q]
            previous[q] = value
    assert 2000 <= total <= 20000 and 12000 <= reached <= 120000
    print(f"{total} requests, {reached} reached pairs, {changes}/{repeats} revisits changed")
    return history


def main():
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and samples == cases(seed)
        assert set(samples) == {"cafe-menu", "rail-preview"}
        print(f"seed {seed} cafe-menu", end="  ")
        menu = _check(samples["cafe-menu"], _menu)
        assert menu[0][2] == menu[0][0] + ". " + menu[0][1]  # intentionally blank note
        assert menu[1][1] == menu[2][1] == "Rupture de stock"
        assert menu[3][1] != menu[0][1]
        assert menu[3][0] == menu[4][0] == menu[7][0] == "Café filtre · Petit"
        assert menu[5] == () and menu[6][0] == "Café filtre · Format S"
        print(f"seed {seed} rail-preview", end="  ")
        rail = _check(samples["rail-preview"], _rail)
        assert rail[0][32] is None and rail[0][64] == "Cancelled"
        assert rail[9][32] == "Track 9" and rail[9][64] == "Expected 5:35 AM"
        assert rail[11][32] == "Quai 9" and rail[11][64] == "Départ prévu à 05 h 35"


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    main()
