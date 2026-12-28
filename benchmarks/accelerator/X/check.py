"""Check the entire review queue after applying each snapshot of assignments."""

from string import ascii_letters, digits

from workload import cases, k, label, post, score, special


def plain_int(value):
    return type(value) is int and abs(value) < 2**63


def field_limits():
    limits = {"chair_trip": (1, 12), "table_move": (1, 12), "mobile_screen": (-1, 60)}
    for r in range(12):
        for name, high in (("limit", 127), ("reset", 60), ("chairs", 127),
                           ("tables", 64), ("screen", 1)):
            limits[f"{name}_{r}"] = (0, high)
    return limits


def check_fields(pairs, limits):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and 1 <= len(field) <= 32
        assert all(c in ascii_letters + digits + "_" for c in field)
        assert field in limits and field not in names
        lower, upper = limits[field]
        assert plain_int(value) and lower <= value <= upper
        names.add(field)
    return names


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) <= 2**20
    initial, frames = payload
    limits = field_limits()
    assert check_fields(initial, limits) == set(limits)
    assert 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert plain_int(k()) and 1 <= k() <= 256
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        check_fields(changes, limits)
        assert type(items) is tuple and max(8, k()) <= len(items) <= 2048
        for item in items:
            assert plain_int(item) and 1 <= item // 2048 <= 127
            assert (item // 16) % 16 < 12
        count += len(items)
    assert 1024 <= count <= 24000
    return count


def independent(item, state):
    profile, gap = divmod(item, 16)
    demand, room = divmod(profile, 16)
    event, screen = divmod(demand, 2)
    people, layout = divmod(event, 4)
    if state[f"limit_{room}"] < people:
        return 60
    minutes = state[f"reset_{room}"]
    if layout != 0:
        chairs = max(0, people - state[f"chairs_{room}"])
        minutes += len(range(0, chairs, 6)) * state["chair_trip"]
    if layout in (2, 3):
        needed = len(range(0, people, 4 if layout == 2 else 2))
        minutes += max(0, needed - state[f"tables_{room}"]) * state["table_move"]
    if screen and state[f"screen_{room}"] == 0:
        if state["mobile_screen"] == -1:
            return 60
        minutes += state["mobile_screen"]
    return minutes - gap * 5


def direct(payload):
    initial, frames = payload
    current = dict(initial)
    answers = []
    previous = ()
    reusable = 0
    for changes, items in frames:
        changed = {key for key, value in changes if current[key] != value}
        current.update(changes)
        priorities = []
        records = []
        for i, item in enumerate(items):
            fields = set()

            def read(key):
                assert type(key) is str and key in current
                fields.add(key)
                return current[key]

            raw = score(item, read)
            assert plain_int(raw) and raw == independent(item, current)
            value = post(raw)
            assert plain_int(value) and value == min(12, len(range(0, raw, 5)))
            if i < len(previous):
                last, reads, old = previous[i]
                if last == item and reads.isdisjoint(changed):
                    assert raw == old
                    reusable += 1
            records.append((item, fields, raw))
            priorities.append(value)
        previous = records
        ranking = sorted(range(len(items)), key=lambda i: (-priorities[i], i))
        answers.append(tuple(ranking[:k()]))
    return tuple(answers), reusable


def check(payload):
    size = validate(payload)
    before = repr(payload)
    expected, reusable = direct(payload)
    reply = special(payload)
    assert repr(payload) == before
    assert type(reply) is tuple and len(reply) == len(expected)
    assert len(repr(reply).encode("ascii")) <= 2**20
    for i, (page, truth) in enumerate(zip(reply, expected)):
        assert type(page) is tuple and len(page) == k()
        assert all(plain_int(position) for position in page)
        assert page == truth, (i, page, truth)
    return reply, expected, size, reusable


def hand_example():
    config = {"chair_trip": 3, "table_move": 2, "mobile_screen": 12}
    for r in range(12):
        config.update({f"limit_{r}": 20, f"reset_{r}": 5, f"chairs_{r}": 8,
                       f"tables_{r}": 2, f"screen_{r}": 0})

    def ticket(people, layout, projection, room, gap):
        return (((people * 4 + layout) * 2 + projection) * 16 + room) * 16 + gap

    items = (ticket(8, 0, 0, 0, 1), ticket(14, 1, 0, 0, 0), ticket(14, 2, 0, 0, 1),
             ticket(14, 3, 0, 0, 1), ticket(20, 0, 1, 0, 1), ticket(21, 1, 1, 0, 15),
             ticket(14, 3, 0, 0, 1), ticket(8, 1, 0, 0, 0), ticket(8, 3, 1, 0, 0),
             ticket(8, 3, 1, 0, 2), ticket(8, 3, 1, 1, 2), ticket(8, 3, 1, 1, 3),
             ticket(8, 0, 0, 1, 1), ticket(8, 1, 0, 1, 0))
    extreme = ticket(127, 3, 1, 11, 15)
    frames = (((), items), ((("mobile_screen", -1), ("screen_1", 1)), items),
              ((("limit_0", 12),), items[:12]), ((), items[::-1] * 20),
              ((("screen_0", 1),), items[::-1] * 20), ((), (extreme,) * 256),
              ((("limit_11", 127), ("table_move", 12), ("mobile_screen", 60)), (extreme,) * 256),
              ((("reset_11", 5),), (extreme,) * 256))
    reply, _, _, _ = check((tuple(config.items()), frames))
    assert reply[0] == (5, 8, 3, 4, 6, 9, 10, 1, 2, 11, 7, 13)
    assert reply[1] == (4, 5, 8, 9, 3, 6, 1, 2, 7, 13, 0, 10)
    assert reply[-1] == tuple(range(12))

    # Vary every gap. Change shared rates while the room has a complete
    # setup, then remove its equipment without changing the bookings.
    config.update(limit_0=24, chairs_0=24, tables_0=12, screen_0=1)
    lanes = tuple(ticket(23, layout, projection, 0, gap)
                  for layout in range(4) for projection in (0, 1) for gap in range(16))
    settings = ((), (("table_move", 4), ("chair_trip", 5), ("mobile_screen", -1)),
                (("chairs_0", 4), ("tables_0", 0), ("screen_0", 0)),
                (("mobile_screen", 0), ("limit_0", 22)),
                (("limit_0", 24), ("table_move", 1)), (("reset_0", 0),),
                (("screen_0", 1), ("chair_trip", 1)), (("chairs_0", 24),))
    check((tuple(config.items()), tuple((changes, lanes) for changes in settings)))


def main():
    title = label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert all(c in ascii_letters + digits + " -" for c in title)
    earlier = {}
    retained = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs and label() == title
        for name, payload in jobs.items():
            assert earlier.get(name) != payload
            earlier[name] = payload
            reply, expected, size, reusable = check(payload)
            retained.append((reply, expected))
            print(seed, name, len(reply), "frames", size, "items", reusable,
                  "unchanged positions with unchanged reads", len(set(reply)), "unique pages")
    hand_example()
    for reply, expected in retained:
        assert reply == expected
    print("all checks passed")


if __name__ == "__main__":
    main()
