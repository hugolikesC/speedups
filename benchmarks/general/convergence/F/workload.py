"""Reconstruct the last recorded status of each rental display kit."""

from random import Random


_OUT, _HELD, _DUE, _MISSING = 1, 2, 4, 8
_BOOK, _CANCEL, _ISSUE, _RETURN = 0, 1, 2, 3
_COMPLETE, _SHORT, _REPLACE, _AUDIT = 4, 5, 6, 7


def _transitions():
    # Each message clears the first mask and sets the second.
    rules = (
        (0, _HELD),
        (_HELD, 0),
        (_HELD, _OUT),
        (_OUT, _DUE),
        (_DUE | _MISSING, 0),
        (_DUE, _MISSING),
        (_MISSING, 0),
        (_OUT | _HELD | _DUE | _MISSING, 0),
    )
    return tuple(bytes((s & ~clear) | put for s in range(16)) for clear, put in rules)


def cases(seed):
    draw = Random(seed).random
    table = _transitions()
    histories = []
    for _ in range(120):
        # The record may start mid-loan, during a check or awaiting a part.
        start = draw()
        if start < 0.50:
            initial = _OUT
        elif start < 0.70:
            initial = _DUE
        elif start < 0.74:
            initial = _MISSING
        else:
            initial = 0
        if draw() < 0.2:
            initial |= _HELD
        state = initial
        events = bytearray()
        for _ in range(280 + int(draw() * 121)):
            p = draw()
            if p < 0.003:
                # A physical stocktake settles outstanding records.
                event = _AUDIT
            elif state & _OUT:
                if state & _HELD:
                    event = _CANCEL if p < 0.08 else _RETURN
                else:
                    event = _BOOK if p < 0.24 else _RETURN
            elif state & _DUE:
                event = _SHORT if p < 0.08 else _COMPLETE
            elif state & _MISSING:
                event = _REPLACE
            elif state & _HELD:
                event = _CANCEL if p < 0.13 else _ISSUE
            else:
                event = _BOOK if p < 0.55 else _ISSUE
            events.append(event)
            state = table[event][state]
        histories.append((initial, bytes(events)))
    return {"Rental desk status for reusable display kits": (table, tuple(histories))}


def special(label, table, histories):
    """Read backwards until each independent field has a last writer."""
    # For these transitions a bit is always set, always clear, or unchanged.
    effects = tuple((row[0], row[0] ^ row[-1]) for row in table)
    all_fields = len(table[0]) - 1
    answers = []
    for initial, events in histories:
        needed = all_fields
        result = 0
        for event in reversed(events):
            put, keep = effects[event]
            result |= needed & put
            needed &= keep
            if not needed:
                break
        answers.append(result | (initial & needed))
    return tuple(answers)
