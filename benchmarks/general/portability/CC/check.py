"""Compare both ticket routers with a minute-by-minute reference."""

from workload import cases, compute, special


class Indexed:
    """Reject whole-row operations during the scalar check."""

    def __init__(self, row):
        self.data = row

    def __getitem__(self, index):
        assert type(index) is int and 0 <= index < 11
        return self.data[index]

    def forbidden(self, *args):
        raise AssertionError("only integer indexing is allowed")

    __len__ = __iter__ = __hash__ = __eq__ = __bool__ = forbidden


def reference(row):
    _, _, opened, received, topic, impact, lang, phone, offset, start, span = row
    skill = (topic << 2) | lang
    due = opened + (480, 120, 30)[impact]
    if due <= received:
        return skill, 2, received, due
    if phone:
        for minute in range(received, due):
            local = (minute + offset) % 1440
            if start <= local < start + span or start <= local + 1440 < start + span:
                return skill, 1, minute, due
    return skill, 0, received, due


def exact(got, expected):
    assert type(got) is tuple and got == expected
    assert len(got) == 4 and all(type(v) is int for v in got)


def check(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    result = special(rows, requests)
    assert type(result) is tuple and len(result) == len(rows)
    for row, answer in zip(rows, result):
        assert type(row) is tuple and len(row) == 11
        assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
        device, serial, opened, received, topic, impact, lang, phone, offset, start, span = row
        assert device >= 0 and serial > 0 and 0 <= opened <= received
        assert 0 <= topic < 4 and 0 <= impact < 3 and 0 <= lang < 4 and phone in (0, 1)
        assert -720 <= offset <= 840 and 0 <= start < 1440 and 1 <= span <= 1440
        want = reference(row)
        exact(answer, want)
        exact(compute(row), want)
        exact(compute(Indexed(row)), want)
    return result


def edges():
    # A deadline exactly at opening, then one minute of slack.
    a = (4, 1, 420, 455, 2, 1, 3, 1, 0, 540, 480)
    b = (4, 2, 421, 455, 2, 1, 3, 1, 0, 540, 480)
    exact(compute(a), (11, 0, 455, 540))
    exact(compute(b), (11, 1, 540, 541))
    # The same terminal changes reply policy and shift between uploads.
    rows = [a, b]
    for offset in (-720, -210, 0, 330, 840):
        for start, span in ((0, 1440), (0, 1), (480, 600), (1380, 120)):
            for elapsed in (-1, 0, 1, span - 1, span, span + 1):
                received = 4320 + start + elapsed - offset
                for age in (0, 29, 30, 31):
                    rows.append((4, len(rows) + 1, received - age, received, 0, 2, 1,
                                 1, offset, start, span))
    rows.append((4, len(rows) + 1, 9900, 9901, 0, 0, 1, 0, 0, 0, 1440))
    check(tuple(rows), ())


def main():
    edges()
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            assert previous is None or job != previous[name]
            rows, requests = job
            replies = check(rows, requests)
            assert {v[1] for v in replies} == {0, 1, 2}
            assert any(v[1] == 1 and v[2] > row[3] for row, v in zip(rows, replies))
            assert special(tuple(reversed(rows)), ()) == tuple(reversed(replies))
            assert replies == tuple(reference(row) for row in rows)
            print(seed, name, len(rows), "tickets checked")
        previous = jobs
    print("OK")


if __name__ == "__main__":
    main()
