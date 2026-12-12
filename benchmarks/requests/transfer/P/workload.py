"""Conditional checkout controls for a multi-recipient order editor."""
from operator import itemgetter
from random import Random


_RECIPIENTS = 12
_METHODS = ("ship", "pickup", "email")
_LAYOUTS = ("short", "region", "customs")
_TEXT = 1 + 8 * _RECIPIENTS
_PRIMARY = 16 * _RECIPIENTS
_ACTIVE = _PRIMARY + 1
_COUNT = _ACTIVE + 16


def _compute(q, read, ask):
    if q == _PRIMARY:
        return read(0)
    if q >= _ACTIVE:
        person = ask(_PRIMARY)
        return 0 if person is None else ask(16 * person + q - _ACTIVE)

    person, field = divmod(q, 16)
    base = 16 * person
    slot = 1 + 8 * person
    if field < 3:
        return int(read(slot) == _METHODS[field])
    if field == 3:  # Physical package
        return ask(base) or ask(base + 1)
    if field == 4:  # Saved address card
        return ask(base) and read(slot + 1)
    if field == 5:  # Enter an address
        return ask(base) and (1 - read(slot + 1))
    if field == 6:  # Region picker
        return ask(base + 5) and int(read(slot + 2) != "short")
    if field == 7:  # Customs details, including for saved addresses
        return ask(base) and int(read(slot + 2) == "customs")
    if field == 8:  # Organization name
        return ask(base + 5) and read(slot + 3)
    if field == 9:  # Alternate collector
        return ask(base + 1) and read(slot + 4)
    if field == 10:  # Gift message editor
        return read(slot + 5)
    if field == 11:  # Wrapping options
        return ask(base + 10) and ask(base + 3)
    if field == 12:  # Gift message preview
        return ask(base + 10) and int(bool(read(slot + 7)))
    # Dispatch date, pickup appointment, or delayed email time.
    return ask(base + field - 13) and read(slot + 6)


def _fields(data, person):
    """Evaluate a complete recipient row directly from its eight controls."""
    i = 1 + 8 * person
    method, saved, layout = data[i], data[i + 1], data[i + 2]
    ship = int(method == "ship")
    pickup = int(method == "pickup")
    email = int(method == "email")
    physical = ship + pickup
    manual = ship * (1 - saved)
    gift, later = data[i + 5], data[i + 6]
    return (
        ship, pickup, email, physical,
        ship * saved, manual, manual * int(layout != "short"), ship * int(layout == "customs"),
        manual * data[i + 3], pickup * data[i + 4],
        gift, gift * physical, gift * int(bool(data[i + 7])),
        later * ship, later * pickup, later * email,
    )


class _Checkout:
    def __init__(self, initial):
        self.data = dict(enumerate(initial))
        self.controls = frozenset(range(_TEXT))
        self.answers = [v for p in range(_RECIPIENTS) for v in _fields(self.data, p)]
        self.answers.append(None)
        self._select()

    def _select(self):
        person = self.data[0]
        self.answers[_PRIMARY] = person
        if person is None:
            self.answers[_ACTIVE:] = [0] * 16
        else:
            start = 16 * person
            self.answers[_ACTIVE:] = self.answers[start:start + 16]

    def apply(self, edits, requests):
        answers = self.answers
        if edits:
            self.data.update(edits)
            if not self.controls.isdisjoint(edits):
                dirty = {(i - 1) // 8 for i in edits if 0 < i < _TEXT}
                for person in dirty:
                    start = 16 * person
                    answers[start:start + 16] = _fields(self.data, person)
                if 0 in edits or self.data[0] in dirty:
                    self._select()
        if len(requests) > 1:
            return itemgetter(*requests)(answers)
        return (answers[requests[0]],) if requests else ()


def special(initial, count, compute):
    """Domain-specific evaluator. Only the current input values are needed."""
    return _Checkout(initial)


def cases(seed: int) -> dict[str, tuple]:
    rng = Random(seed)

    def pick(low, high):
        return low + int(rng.random() * (high - low + 1))

    # No primary recipient until the operator opens the first card.
    data = [None]
    for _ in range(_RECIPIENTS):
        data.extend((_METHODS[pick(0, 2)], pick(0, 1), _LAYOUTS[pick(0, 2)],
                     pick(0, 1), pick(0, 1), 0, pick(0, 1), None))
    for person in range(_RECIPIENTS):
        data.extend(("", f"Recipient {person + 1}", ""))  # Reference, label and staff memo

    order = list(range(_RECIPIENTS))
    for i in range(len(order) - 1, 0, -1):
        j = pick(0, i)
        order[i], order[j] = order[j], order[i]

    # The toolbar stays mounted on the overview, even with the editor closed.
    toolbar = (_ACTIVE + 3, _ACTIVE + 5, _ACTIVE + 12)
    editor = (_PRIMARY,) + tuple(range(_ACTIVE, _COUNT)) + toolbar
    cards = tuple(16 * p + f for p in range(_RECIPIENTS) for f in (0, 1, 2, 10))
    review = (_PRIMARY,) + tuple(range(_PRIMARY)) + toolbar
    frames = []
    for index, person in enumerate(order):
        slot = 1 + 8 * person
        draft = _TEXT + 3 * person
        other = 1 + 8 * order[(index + 1) % _RECIPIENTS]
        reference = f"B{person + 1:02d}{pick(100, 999)}"
        frames.append(({0: person}, cards + editor))
        for length in (1, 2, 3):
            frames.append(({draft: reference[:length]}, editor))

        # A saved destination refreshes in the background without a paint.
        frames.append(({other + 1: 1 - data[other + 1], other + 2: _LAYOUTS[pick(0, 2)]}, ()))
        frames.append(({draft: reference[:4]}, editor))
        # A mail merge supplies the message before the gift controls open.
        frames.append(({slot + 7: f"Gift {reference}", draft + 2: "Imported"}, editor))
        frames.append(({slot + 5: 1}, editor))
        frames.append(({draft: reference[:5]}, editor))
        frames.append(({slot: _METHODS[pick(0, 2)], slot + 6: pick(0, 1)}, editor))
        frames.append(({draft: reference}, editor))
        commit = {draft + 1: f"Parcel {reference}", draft + 2: "Reviewed"}
        if index % 4 == 3:
            commit[0] = None
            frames.append((commit, review))
        else:
            frames.append((commit, editor))

    return {"checkout-visibility": (tuple(data), _COUNT, _compute, frames)}
