"""Translation and review of short gallery-guide messages."""
from operator import itemgetter
from random import Random


_CODES = ("de", "es", "fr", "ja")
_GALLERIES = 10
_INPUTS = 69      # scope, four sources, sixteen four-string translation records
_QUESTIONS = 47  # four sources, sixteen previews and statuses, eleven summaries
_INBOX = _GALLERIES * _QUESTIONS


def _phase(stages):
    result = "ready"
    for stage in stages:
        if stage == "translate":
            return stage
        if stage == "review":
            result = stage
    return result


def _compute(q, read, ask):
    if q >= _INBOX:
        code = _CODES[q - _INBOX]
        return " ".join(f"G{g + 1:02d}" for g in range(_GALLERIES)
                        if ask(g * _QUESTIONS + 45) == code)

    g, field = divmod(q, _QUESTIONS)
    base, src = g * _QUESTIONS, g * _INPUTS
    if field < 4:
        return read(src + 1 + field).strip()
    if field < 20:
        cell = field - 4
        draft = src + 5 + 4 * cell
        source = ask(base + cell % 4)
        if source and read(draft).strip() == source:
            return read(draft + 1).strip()
        return ""
    if field < 36:
        cell = field - 20
        text = ask(base + 4 + cell)
        if not text:
            return "translate"
        receipt = src + 7 + 4 * cell
        if (read(receipt).strip() == ask(base + cell % 4)
                and read(receipt + 1).strip() == text):
            return "ready"
        return "review"
    if field < 40:
        lang = field - 36
        if _CODES[lang] not in read(src).split():
            return "off"
        return _phase(ask(base + 20 + lang * 4 + j) for j in range(4))
    if field < 44:
        lang = field - 40
        stage = ask(base + 36 + lang)
        if stage in ("translate", "review"):
            for j in range(4):
                cell = lang * 4 + j
                if ask(base + 20 + cell) == stage:
                    return ask(base + j if stage == "translate" else base + 4 + cell)
        return ""
    if field == 44:
        required = read(src).split()
        if not required:
            return "held"
        return _phase(ask(base + 36 + _CODES.index(code)) for code in required)
    if field == 45:
        stage = ask(base + 44)
        if stage in ("translate", "review"):
            for code in read(src).split():
                if ask(base + 36 + _CODES.index(code)) == stage:
                    return code
        return ""
    code = ask(base + 45)
    return ask(base + 40 + _CODES.index(code)) if code else ""


class _Board:
    """Keep the finite answer table current, independently of page contents."""

    def __init__(self, initial, count):
        self.inputs = [s.strip() for s in initial]
        self.answers = [""] * count
        self.tags = tuple(f"G{i:02d}" for i in range(1, _GALLERIES + 1))
        for g in range(_GALLERIES):
            self._update(g, 0xffff)
        self._inboxes()

    def _inboxes(self):
        a = self.answers
        buckets = {code: [] for code in _CODES}
        for tag, code in zip(self.tags, a[45:_INBOX:_QUESTIONS]):
            if code:
                buckets[code].append(tag)
        a[_INBOX:] = [" ".join(buckets[code]) for code in _CODES]

    def _update(self, g, dirty):
        raw, a = self.inputs, self.answers
        src, q = _INPUTS * g, _QUESTIONS * g
        a[q:q + 4] = raw[src + 1:src + 5]
        while dirty:
            bit = dirty & -dirty
            dirty ^= bit
            cell = bit.bit_length() - 1
            source = a[q + cell % 4]
            pos = src + 5 + 4 * cell
            text = raw[pos + 1] if source and raw[pos] == source else ""
            a[q + 4 + cell] = text
            if not text:
                state = "translate"
            elif raw[pos + 2] == source and raw[pos + 3] == text:
                state = "ready"
            else:
                state = "review"
            a[q + 20 + cell] = state

        # Rebuild the small summary even if only the language order changed.
        a[q + 36:q + 44] = ("off",) * 4 + ("",) * 4
        active = raw[src].split()
        phase = "ready" if active else "held"
        owner = task = ""
        for code in active:
            lang = _CODES.index(code)
            first = q + 20 + 4 * lang
            states = a[first:first + 4]
            if "translate" in states:
                status = "translate"
                item = a[q + states.index(status)]
            elif "review" in states:
                status = "review"
                item = a[q + 4 + 4 * lang + states.index(status)]
            else:
                status, item = "ready", ""
            a[q + 36 + lang], a[q + 40 + lang] = status, item
            if ((status == "translate" and phase != "translate")
                    or (status == "review" and phase == "ready")):
                phase, owner, task = status, code, item
        reroute = a[q + 45] != owner
        a[q + 44:q + 47] = phase, owner, task
        return reroute

    def apply(self, edits, requests):
        dirty = {}
        for i, raw in edits.items():
            value = raw.strip()
            if value == self.inputs[i]:
                continue
            self.inputs[i] = value
            g, slot = divmod(i, _INPUTS)
            if slot == 0:
                mask = 0  # Scope affects summaries only.
            elif slot < 5:
                mask = 0x1111 << (slot - 1)  # All languages for one source.
            else:
                mask = 1 << ((slot - 5) // 4)
            dirty[g] = dirty.get(g, 0) | mask
        moved = False
        for g, mask in dirty.items():
            if self._update(g, mask):
                moved = True
        if moved:
            self._inboxes()
        if len(requests) > 1:
            return itemgetter(*requests)(self.answers)
        return (self.answers[requests[0]],) if requests else ()


def special(initial, count, compute):
    return _Board(initial, count)


def _copy(g, next_room):
    """Synthetic source copy followed by four target-language versions."""
    return (
        (f"Gallery {g}", f"Play track {g}", f"Next room {next_room}", f"Exit {g}"),
        (f"Saal {g}", f"Titel {g} abspielen", f"Weiter zu Saal {next_room}", f"Ausgang {g}"),
        (f"Sala {g}", f"Reproducir pista {g}", f"Siguiente sala {next_room}", f"Salida {g}"),
        (f"Salle {g}", f"Écouter la piste {g}", f"Salle suivante {next_room}", f"Sortie {g}"),
        (f"展示室{g}", f"音声{g}を再生", f"次は展示室{next_room}", f"出口{g}"),
    )


def _schedule(rng, g, initial, changes):
    first, base = g * 10, g * _INPUTS
    order = list(range(4))
    rng.shuffle(order)
    a, b, c, d = order
    room = (g + rng.randrange(1, _GALLERIES - 1)) % _GALLERIES + 1
    copy = _copy(g + 1, room)
    initial.extend(("", *copy[0]))
    initial.extend([""] * 64)

    def scope(day, *languages):
        changes[first + day][base] = " ".join(_CODES[i] for i in languages)

    def record(day, lang, lines=range(4), review=False):
        updates = changes[first + day]
        for j in lines:
            i = base + 5 + 16 * lang + 4 * j + (2 if review else 0)
            updates[i], updates[i + 1] = copy[0][j], copy[lang + 1][j]

    scope(0, a, b)
    record(1, a, (0, 1))
    record(2, a, (2, 3))
    record(3, b)
    record(4, a, review=True)
    record(5, b, review=True)
    record(6, c, (0, 1))  # Prepare a language before its tour is confirmed.
    scope(7, c, a)
    record(8, c, (2, 3))
    record(9, c, review=True)
    copy = _copy(g + 1, room % _GALLERIES + 1)
    changes[first + 10][base + 3] = copy[0][2]  # Reroute visitors.
    record(11, b, (2,))  # The second language is currently out of scope.
    record(12, b, (2,), review=True)
    record(12, a, (2,))
    record(13, c, (2,))
    record(14, c, (2,), review=True)
    record(15, a, (2,), review=True)
    scope(16, b, a, c)
    track = base + 5 + 16 * b + 4
    changes[first + 17][track + 1] = copy[b + 1][1] + " ▶"
    changes[first + 18][track + 3] = copy[b + 1][1] + " ▶"
    scope(19, d, c, b)
    record(20, d)
    record(21, d, review=True)
    scope(22)
    changes[first + 23][base + 6 + 16 * d] = "  " + copy[d + 1][0] + " "
    scope(24, a, b, c, d)


def cases(seed: int):
    rng = Random(seed)
    initial, frames = [], []
    changes = [{} for _ in range(120)]
    for g in range(_GALLERIES):
        _schedule(rng, g, initial, changes)

    dashboard = tuple(g * _QUESTIONS + j for g in range(_GALLERIES) for j in (44, 45, 46))
    dashboard += tuple(range(_INBOX, _INBOX + 4))
    for t, edits in enumerate(changes):
        requests = ()
        if t % 10 != 1:  # A background save without a visible page.
            focus = max(0, min(t // 10, _GALLERIES - 1) - rng.randrange(2))
            q = focus * _QUESTIONS
            lang = rng.randrange(4)
            detail = tuple(q + offset + 4 * lang + j for offset in (4, 20) for j in range(4))
            requests = dashboard + tuple(range(q + 36, q + 47)) + detail
        frames.append((edits, requests))
    return {"gallery-translation-board": (tuple(initial), _INBOX + 4, _compute, frames)}
