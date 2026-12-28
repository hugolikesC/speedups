"""Exact, ordered prefix-fold replies across interleaved edits and reads."""

from dataclasses import dataclass


@dataclass
class Work:
    calls: int = 0        # step evaluations
    stores: int = 0       # checkpoint stores after setup
    cuts: int = 0         # suffix invalidations on edits
    marks: int = 0        # input dirty-bit sets, even repeated ones
    probes: int = 0       # lowest-set-bit extractions
    checks: int = 0       # dirty bits removed and old states compared
    equal: int = 0        # matching old states
    pushes: int = 0       # successor dirty-bit sets
    audits: int = 0       # budget tests
    credit: int = 0       # certified skipped steps, guarded policy only
    declined: int = 0     # switches to ordinary prefix caching

    def upkeep(self):
        return self.marks + self.probes + self.checks + self.pushes + self.audits


def direct(initial, events, start, step):
    """An int requests a prefix. A pair replaces one input item."""
    items = list(initial)
    replies = []
    work = Work()
    for event in events:
        if type(event) is not int:
            i, value = event
            items[i] = value
            continue
        state = start
        for i in range(event):
            state = step(state, items[i])
            work.calls += 1
        replies.append(state)
    return replies, work


def first(mask, work):
    work.probes += 1
    return (mask & -mask).bit_length() - 1


def shared(initial, events, start, step, policy="guard"):
    """Policies are 'prefix' (truncate), 'repair' (always) and 'guard' (budgeted)."""
    items = list(initial)
    states = [start] * (len(items) + 1)
    replies = []
    work = Work()
    high = pending = 0
    repair = policy != "prefix"
    guard = policy == "guard"
    for event in events:
        if type(event) is not int:
            i, value = event
            items[i] = value
            if i >= high:
                continue
            if not repair:
                high = i
                work.cuts += 1
                continue
            pending |= 1 << i
            work.marks += 1
        else:
            k = event
            had_pending = bool(pending)
            # Unmarked edges below high still satisfy their local recurrence.
            while pending:
                i = first(pending, work)
                if i >= k:
                    break
                pending ^= 1 << i
                new = step(states[i], items[i])
                work.calls += 1
                work.checks += 1
                if new == states[i + 1]:
                    work.equal += 1
                    if guard:
                        end = min(high, k)
                        if pending:
                            end = min(end, first(pending, work))
                        work.credit += end - (i + 1)
                else:
                    states[i + 1] = new
                    work.stores += 1
                    if i + 1 < high:
                        pending |= 1 << (i + 1)
                        work.pushes += 1

            while high < k:
                states[high + 1] = step(states[high], items[high])
                high += 1
                work.calls += 1
                work.stores += 1
            replies.append(states[k])
            if not had_pending:
                continue

        if guard:
            work.audits += 1
            if work.upkeep() > 32 + 4 * work.credit:
                # Keep the verified prefix only. No future budget checks.
                if pending:
                    high = first(pending, work)
                    pending = 0
                guard = repair = False
                work.declined = 1
    return replies, work


def style(flags, layer):
    mask, bits = layer
    return (flags & ~mask) | bits


def wrap(cursor, width):
    line, used = cursor
    end = used + bool(used) + width
    return (line, end) if end <= 32 else (line + 1, width)


def finish(t, job):
    release, duration = job
    return max(t, release) + duration


def add(total, value):
    return total + value


def fanout(item):
    """Two separated edits per round, with a superseded write at the first."""
    data = tuple(item(i, 0) for i in range(64))
    events = [64]
    for r in range(24):
        a, b = 7 * r % 24, 32 + 5 * r % 24
        events.extend(((a, item(a, 1)), a, (a, item(a, 2)), (b, item(b, 1)),
                       a + 1, b + 1, b, 64, 8, 32, 16, 64, 48, 63, 24, 0, 48, 32, 64))
    return data, events


def layer(i, revision):
    shift = 2 * (i % 6)
    return 3 << shift, ((i + revision) % 4) << shift


def examples():
    yield "styles", *fanout(layer), 0, style
    yield "layout", *fanout(lambda i, r: 1 + (7 * i + r) % 11), (0, 0), wrap
    yield "jobs", *fanout(lambda i, r: (24 * (i // 4), 1 + i % 4 + r)), 0, finish
    yield "sum", *fanout(lambda i, r: i + r), 0, add
    dense = [64]
    for r in range(1, 9):
        dense.extend((i, r) for i in range(64))
        dense.append(64)
    yield "dense", (0,) * 64, dense, 0, add
    yield "cold", (1,) * 64, [1], 0, add


def run():
    print("case n edits replies policy calls stores cuts marks probes checks equal pushes audits credit declined")
    for name, data, events, start, step in examples():
        expect, base = direct(data, events, start, step)
        common = name, len(data), len(events) - len(expect), len(expect)
        print(*common, "direct", *vars(base).values())
        for policy in ("prefix", "repair", "guard"):
            actual, work = shared(data, events, start, step, policy)
            assert actual == expect
            if policy == "prefix":
                prefix_calls = work.calls
            assert work.calls + work.credit <= prefix_calls <= base.calls
            assert work.stores + work.equal == work.calls
            if policy == "guard":
                assert work.upkeep() <= 32 + 4 * work.credit + 3 * len(data) + 3
            print(*common, policy, *vars(work).values())


if __name__ == "__main__":
    run()
