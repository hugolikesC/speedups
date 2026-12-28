"""One side of a floor hockey scoreboard with two timed penalty slots."""

from random import Random


_TICK = 0
_MINOR = 1
_GOAL = 2
_SECONDS = 120
_CAPACITY = 240


def cases(seed):
    states = range(_CAPACITY + 1)
    table = (
        bytes(max(0, t - 1) for t in states),
        bytes(t + _SECONDS if t <= _SECONDS else t for t in states),
        bytes(_SECONDS if t > _SECONDS else 0 for t in states),
    )
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    histories = []
    for _ in range(32):
        carry = pick(20)
        if carry < 14:
            initial = 0
        elif carry < 19:
            initial = 1 + pick(_SECONDS)
        else:
            initial = _SECONDS + 1 + pick(_SECONDS)

        penalties = pick(4) + pick(3)
        goals = pick(3) + pick(2)
        actions = [(pick(1201), _MINOR) for _ in range(penalties)]
        actions.extend((pick(1201), _GOAL) for _ in range(goals))
        # The scorer enters penalties before opposing goals at the same tick.
        log = bytearray()
        previous = 0
        for elapsed, action in sorted(actions):
            log.extend(bytes(elapsed - previous))
            log.append(action)
            previous = elapsed
        log.extend(bytes(1200 - previous))
        histories.append((initial, bytes(log)))
    return {"Floor hockey penalty clock after opposing goals": (table, tuple(histories))}


def special(label, table, histories):
    """Locate a sufficient suffix and advance its clock in whole tick runs."""
    answers = []
    for state, log in histories:
        end = len(log)
        pos = end
        # A tick or goal consumes at least one second of any positive balance.
        # A full capacity of such actions therefore guarantees an empty clock.
        while pos >= _CAPACITY:
            award = log.rfind(_MINOR, pos - _CAPACITY, pos)
            if award < 0:
                state = 0
                break
            pos = award
        else:
            pos = 0  # No proof of an empty clock. Keep the supplied initial state.

        if pos < end:
            award = log.find(_MINOR, pos)
            goal = log.find(_GOAL, pos)
            while award >= 0 or goal >= 0:
                if goal < 0 or (award >= 0 and award < goal):
                    at = award
                    award = log.find(_MINOR, at + 1)
                else:
                    at = goal
                    goal = log.find(_GOAL, at + 1)
                state = table[log[at]][max(0, state - (at - pos))]
                pos = at + 1
            state = max(0, state - (end - pos))
        answers.append(state)
    return tuple(answers)
