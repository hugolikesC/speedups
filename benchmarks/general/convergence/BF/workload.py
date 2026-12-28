"""Recover the final dashboard state of a four-lane carton sorter."""

from random import Random


PACK, DIVERT, RESET = 0, 1, 2
HOLD, SINGLE, AUTO, BACK = 3, 4, 5, 6


def _step(event, state):
    mode, rest = divmod(state, 12)
    outcome, lane = divmod(rest, 4)
    if event == RESET:
        return 0
    if event == PACK:
        outcome = 1
        lane = (lane + 1) % 4
    elif event == DIVERT:
        outcome = 2
    elif event == BACK:
        lane = (lane - 1) % 4
    else:
        mode = event - HOLD
    return 12 * mode + 4 * outcome + lane


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(_step(e, s) for s in range(36)) for e in range(7))
    histories = []
    for _ in range(24):
        initial = pick(36)
        log = bytearray()
        for shift in range(3):
            # A handover can retain the settings or include a restart.
            if shift and pick(2):
                log.append(RESET)
            for _ in range(4 + pick(2)):
                log.append(HOLD)
                if pick(5) == 0:
                    log.append(BACK)
                if pick(3):
                    log.extend((SINGLE, PACK))
                log.append(AUTO)
                # Diverted cartons go to rework and leave the lane unchanged.
                rate = 1 + pick(5)
                for _ in range(200 + pick(141)):
                    log.append(DIVERT if pick(100) < rate else PACK)
        # The recording can end in production, between lots or in a sample run.
        tail = pick(6)
        if tail == 0:
            log.append(HOLD)
        elif tail == 1:
            log.extend((HOLD, SINGLE, PACK))
        histories.append((initial, bytes(log)))
    return {"Carton sorter modes and output lanes": (table, tuple(histories))}


def special(label, table, histories):
    answers = []
    for initial, log in histories:
        start = log.rfind(RESET) + 1
        base = table[RESET][initial] if start else initial
        if start == len(log):
            answers.append(base)
            continue

        # The latest selector and latest carton decide independent fields.
        last_mode = max(log.rfind(HOLD, start), log.rfind(SINGLE, start),
                        log.rfind(AUTO, start))
        mode = log[last_mode] - HOLD if last_mode >= 0 else base // 12
        last_carton = max(log.rfind(PACK, start), log.rfind(DIVERT, start))
        outcome = log[last_carton] + 1 if last_carton >= 0 else (base // 4) % 3
        lane = (base + log.count(PACK, start) - log.count(BACK, start)) % 4
        answers.append(12 * mode + 4 * outcome + lane)
    return tuple(answers)
