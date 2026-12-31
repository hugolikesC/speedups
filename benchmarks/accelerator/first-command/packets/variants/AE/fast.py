"""Four fixed calculations for a batch of rink reservations."""


def _changes(nxt, fees, requests):
    size = nxt.index(0) + 1
    # A few requests can sum short spans directly in the built-in loop.
    prefix = lap = None
    if len(requests) > 3:
        from itertools import accumulate
        prefix = tuple(accumulate(fees[:size], initial=0))
        lap = prefix[-1]

    answers = []
    for pos, steps in requests:
        paid = 0
        while pos >= size and steps:
            paid += fees[pos]
            pos = nxt[pos]
            steps -= 1
        if steps:
            turns, end = divmod(pos + steps, size)
            if prefix is not None:
                paid += turns * lap + prefix[end] - prefix[pos]
            else:
                if turns:
                    if lap is None:
                        lap = sum(fees[:size])
                    paid += turns * lap
                if end > pos:
                    paid += sum(fees[pos:end])
                elif end < pos:
                    paid -= sum(fees[end:pos])
            pos = end
        answers.append((pos, paid))
    return tuple(answers)


def _sessions(state, plan, ticks):
    if ticks == 0:
        return state

    width = len(state) - 2
    period = len(plan)
    cycles, rest = divmod(ticks, period)
    last = plan[rest - 1]
    # A booking survives only if its shift has not reached the front.
    a = last[0][-1]
    if width == 1:
        pending = (a,)
    else:
        prior = plan[(rest - 2) % period]
        a += prior[1][-1] if ticks > 1 else state[1]
        b = last[1][-1]
        if width == 2:
            pending = (a, b)
        else:
            b += prior[2][-1] if ticks > 1 else state[2]
            if ticks >= 2:
                a += plan[(rest - 3) % period][2][-1] if ticks > 2 else state[2]
            pending = (a, b, last[2][-1])

    # Charge each incoming booking to admissions, then correct for queues.
    moved = sum(state[:-2]) - sum(pending)
    admitted, vacant = state[-2] + moved, state[-1] - moved
    for i, phase in enumerate(plan[:ticks]):
        uses = cycles + (i < rest)
        incoming = phase[0][-1]
        if width > 1:
            incoming += phase[1][-1]
            if width == 3:
                incoming += phase[2][-1]
        admitted += uses * (phase[-2][-1] + incoming)
        vacant += uses * (phase[-1][-1] - incoming)
    return pending + (admitted, vacant)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            prices = data["tariffs"]
            answer = 0
            for code, people, hire, credits in data["bookings"]:
                _, entry, rental, credit = prices[code - 1]
                answer += people * entry + hire * rental - credits * credit
        elif kind == "ranges":
            n = data["n"]
            # The four gaps around the three ordered endpoints sum to n-1.
            charge = (2 * n + 2) * data["ice"] + (n + 3) * data["coach"]
            answer = charge * n * (n + 1) * (n + 2) // 24
        elif kind == "walk":
            answer = _changes(*data)
        elif kind == "step":
            answer = _sessions(*data)
        else:
            raise ValueError("unknown job kind")
        answers.append(answer)
    return tuple(answers)
