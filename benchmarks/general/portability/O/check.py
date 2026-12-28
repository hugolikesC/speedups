"""Independent dispatch simulation and input checks. Run python3 -B check.py."""

from itertools import product

import workload


class IndexedRow:
    """Expose only scalar, nonnegative integer field access."""
    __slots__ = ("fields",)

    def __init__(self, fields):
        self.fields = fields

    def __getitem__(self, key):
        assert type(key) is int and 0 <= key < 7
        return self.fields[key]

    def forbidden(self, *args):
        raise AssertionError("Only integer indexing is available")

    __iter__ = __len__ = __hash__ = __eq__ = __bool__ = forbidden


def reference(row):
    minute, chats, calls, chat_age, call_age, free, reserve = row
    queues = [(minute - chat_age + 3, 0, chats), (minute - call_age + 12, 1, calls)]
    seats = free
    if any(size and deadline <= minute for deadline, channel, size in queues):
        seats += reserve
    assigned = [0, 0]
    for _, channel, size in sorted(queues):
        while size and seats:
            assigned[channel] += 1
            size -= 1
            seats -= 1
    done = sum(assigned)
    return assigned[0], assigned[1], max(0, done - free), chats + calls - done


def verify(rows):
    expected = tuple(map(reference, rows))
    for result in (tuple(map(workload.compute, rows)),
                   tuple(workload.compute(IndexedRow(row)) for row in rows),
                   workload.special(rows, ())):
        assert type(result) is tuple and result == expected
        assert all(type(reply) is tuple and len(reply) == 4 and
                   all(type(x) is int for x in reply) for reply in result)
    assert workload.special(rows[::-1], ()) == expected[::-1]
    return expected


def edge_cases():
    # Equal deadlines favor chat. One minute later on the callback clock
    # reverses that allocation. An overdue item can also release a reserve.
    assert verify(((20, 2, 2, 3, 12, 1, 0),
                   (20, 2, 2, 3, 13, 1, 0),
                   (20, 1, 1, 2, 11, 0, 2),
                   (20, 1, 1, 3, 11, 0, 4))) == (
        (1, 0, 0, 3), (0, 1, 0, 3), (0, 0, 0, 2), (1, 1, 2, 0))
    rows = tuple((30, a, b, x, y, seats, reserve)
                 for a, b, x, y, seats, reserve in product(
                     (0, 1, 4), (0, 1, 3), (0, 2, 3, 4, 20), (0, 11, 12, 13, 29),
                     (0, 1, 4, 7), (0, 1, 4))
                 if (a or not x) and (b or not y))
    verify(rows)
    print("boundary combinations", len(rows))


def main():
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    previous = {}
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            assert type(rows) is tuple and len(rows) == 480
            assert type(requests) is tuple and requests == ()
            for minute, row in enumerate(rows):
                assert type(row) is tuple and len(row) == 7
                assert all(type(x) is int and 0 <= x < 2**30 for x in row)
                t, chats, calls, chat_age, call_age, free, reserve = row
                assert t == minute and max(chat_age, call_age) <= t
                assert (chats or not chat_age) and (calls or not call_age)
                assert free <= (18 if 178 <= t < 240 else 22) and reserve <= 4
            replies = verify(rows)
            if name in previous:
                old_rows, old_replies = previous[name]
                assert rows != old_rows and replies != old_replies
            previous[name] = rows, replies
            assert any(x[3] for x in replies) and any(not x[3] for x in replies)
            print(seed, name, "answered", len(replies), "borrowed on",
                  sum(bool(x[2]) for x in replies), "deferred on",
                  sum(bool(x[3]) for x in replies))
        regular, surge = jobs["ordinary"][0], jobs["adverse"][0]
        assert regular[:298] == surge[:298] and regular[298] != surge[298]
        assert max(r[1] for r in surge) > max(r[1] for r in regular)
    edge_cases()
    print("All indexed and ordinary replies agree with the seat-by-seat reference.")


if __name__ == "__main__":
    main()
