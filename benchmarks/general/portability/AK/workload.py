"""Build a support worklist from a snapshot of unresolved tickets."""

from random import Random


_REVIEW = 43200
_REMIND_AFTER = 4320
_FIRST = (240, 60)
_FOLLOWING = (480, 120)
_SOON = 15
_IDLE = (0, 0, 0, 0, 0)


def compute(row):
    customer = row[4]
    agent = row[5]
    if agent >= customer:
        remaining = agent + _REMIND_AFTER - _REVIEW
        if remaining > 0:
            return _IDLE
        action = 1
    else:
        targets = _FOLLOWING if agent else _FIRST
        remaining = customer + targets[row[3]] - _REVIEW
        if remaining < 0:
            action = 4
        elif remaining <= _SOON:
            action = 3
        else:
            action = 2
    return action, row[0], row[1], row[2], remaining


def special(rows, requests):
    """Use fixed cutoffs for this refresh and fill the result in input order."""
    remind = _REVIEW - _REMIND_AFTER
    first = (_REVIEW - _FIRST[0], _REVIEW - _FIRST[1])
    later = (_REVIEW - _FOLLOWING[0], _REVIEW - _FOLLOWING[1])
    results = []
    append = results.append
    for ticket, team, owner, plan, customer, agent in rows:
        if customer <= agent:
            if agent > remind:
                append(_IDLE)
                continue
            remaining = agent - remind
            action = 1
        else:
            remaining = customer - (later[plan] if agent else first[plan])
            action = 4 if remaining < 0 else 3 if remaining <= _SOON else 2
        append((action, ticket, team, owner, remaining))
    return tuple(results)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    ordinary, adverse = [], []
    for ticket in range(10001, 10641):
        team = 1 + draw(6)
        owner = draw(9)
        plan = 1 if draw(5) == 0 else 0
        kind = draw(32)
        if kind == 0:
            customer = _REVIEW - draw(300)
            agent = 0
        elif kind == 1:
            customer = _REVIEW - draw(600)
            agent = customer - 1 - draw(1440)
        else:
            age = 1 + draw(75 * 60)
            agent = _REVIEW - age
            customer = agent - 1 - draw(360)
        ordinary.append((ticket, team, owner, plan, customer, agent))

        # A service notice prompts many previously silent customers to reply.
        if agent >= customer and draw(5) != 0:
            customer = _REVIEW - draw(min(_REVIEW - agent, 180))
        adverse.append((ticket, team, owner, plan, customer, agent))

    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
