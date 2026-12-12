"""Regional editions of an illustrated software handbook."""
from collections import defaultdict
from operator import itemgetter
from random import Random


_SECTIONS = 60
_LINES = 8
_LANGS = 6  # fr, es, pt, fr-CA, es-MX, pt-BR
_ROW = 25   # one source and four fields for each locale
_PAGE = _ROW * _LINES
_END = _LANGS + _SECTIONS * _PAGE
_COUNT = _END + _SECTIONS * _LANGS * 4
_GAP = "⟨missing⟩"


def _compute(q, read, ask):
    if q < _LANGS:
        return read(q)
    if q >= _END:
        group, detail = divmod(q - _END, 4)
        section, lang = divmod(group, _LANGS)
        base = _LANGS + section * _PAGE + lang
        if detail == 0:
            lines = (ask(base + 19 + j * _ROW) for j in range(_LINES))
            return "\n".join(_GAP if text is None else text for text in lines)
        statuses = (ask(base + 13 + j * _ROW) for j in range(_LINES))
        if detail == 1:
            return sum(status in ("parent", "source") for status in statuses)
        target = "replacement" if detail == 2 else "missing"
        return sum(status == target for status in statuses)

    field = (q - _LANGS) % _ROW
    if field == 0:
        return read(q)
    base = q - field
    role, lang = divmod(field - 1, _LANGS)
    if role == 0:  # A local replacement supersedes an import for the same source.
        source = ask(base)
        if source is None:
            return None
        pos = base + 1 + 4 * lang
        edit = read(pos + 3)
        if edit is not None and read(pos + 2) == source:
            return edit
        raw = read(pos + 1)
        return raw if raw is not None and read(pos) == source else None
    if role == 1:
        local = ask(base + 1 + lang)
        if local is not None:
            return local
        return ask(base + 7 + lang - 3) if lang >= 3 else ask(base)
    if role == 2:
        local = ask(base + 1 + lang)
        if local is not None:
            return "replacement" if type(local) is str else "import"
        if lang >= 3 and ask(base + 1 + lang - 3) is not None:
            return "parent"
        return "missing" if ask(base) is None else "source"
    value = ask(base + 7 + lang)
    if value is None:
        return None
    text = value.decode("utf-8", "replace") if type(value) is bytes else value
    return text.replace("{app}", ask(lang), 1) if "{app}" in text else text


class _Desk:
    """Directly maintain one current answer per addressable field."""

    def __init__(self, initial, count):
        self.data = list(initial)
        self.answers = [None] * count
        self.answers[:_LANGS] = initial[:_LANGS]
        self.templates = [{} for _ in range(_LANGS)]
        for base in range(_LANGS, _END, _ROW):
            self._line(base)
        for section in range(_SECTIONS):
            self._summaries(section)

    def _line(self, base, languages=range(_LANGS)):
        data, a = self.data, self.answers
        source = a[base] = data[base]
        for lang in languages:  # Parent locales must come first.
            pos = base + 1 + 4 * lang
            own = None
            if source is not None:
                if data[pos + 2] == source:
                    own = data[pos + 3]
                if own is None and data[pos] == source:
                    own = data[pos + 1]
            a[base + 1 + lang] = own
            if own is not None:
                chosen = own
                status = "import" if type(own) is bytes else "replacement"
            elif lang >= 3 and a[base + 1 + lang - 3] is not None:
                chosen = a[base + 1 + lang - 3]
                status = "parent"
            else:
                chosen = source
                status = "source" if source is not None else "missing"
            a[base + 7 + lang] = chosen
            a[base + 13 + lang] = status
            text = chosen.decode("utf-8", "replace") if type(chosen) is bytes else chosen
            if text is not None and "{app}" in text:
                self.templates[lang][base] = text
                text = text.replace("{app}", a[lang], 1)
            else:
                self.templates[lang].pop(base, None)
            a[base + 19 + lang] = text

    def _summaries(self, section, languages=range(_LANGS)):
        a = self.answers
        start = _LANGS + section * _PAGE
        for lang in languages:
            out = _END + 4 * (section * _LANGS + lang)
            statuses = a[start + 13 + lang:start + _PAGE:_ROW]
            lines = a[start + 19 + lang:start + _PAGE:_ROW]
            missing = statuses.count("missing")
            if missing:
                lines = [_GAP if line is None else line for line in lines]
            a[out] = "\n".join(lines)
            a[out + 1] = statuses.count("source") + statuses.count("parent")
            a[out + 2] = statuses.count("replacement")
            a[out + 3] = missing

    def apply(self, edits, requests):
        rows, sections = defaultdict(set), defaultdict(set)
        names = []
        for i, value in edits.items():
            old = self.data[i]
            if type(old) is type(value) and old == value:
                continue
            self.data[i] = value
            if i < _LANGS:
                self.answers[i] = value
                names.append(i)
            else:
                field = (i - _LANGS) % _ROW
                affected = rows[i - field]
                if field == 0:
                    affected.update(range(_LANGS))
                else:
                    lang = (field - 1) // 4
                    affected.add(lang)
                    if lang < 3:
                        affected.add(lang + 3)
        for base, languages in rows.items():
            self._line(base, sorted(languages))
            sections[(base - _LANGS) // _PAGE].update(languages)
        # Reuse the undecorated text, including text borrowed from another locale.
        for lang in names:
            for base, text in self.templates[lang].items():
                self.answers[base + 19 + lang] = text.replace("{app}", self.answers[lang], 1)
                sections[(base - _LANGS) // _PAGE].add(lang)
        for section, languages in sections.items():
            self._summaries(section, languages)
        if len(requests) > 1:
            return itemgetter(*requests)(self.answers)
        return (self.answers[requests[0]],) if requests else ()


def special(initial, count, compute):
    return _Desk(initial, count)


def _lesson(number):
    words = (
        ("Lesson", "Open folder", "Select photo", "Apply filter", "Show panel",
         "Save version", "Print copy", "Help"),
        ("Leçon", "Ouvrir le dossier", "Choisir la photo", "Appliquer le filtre",
         "Afficher le panneau", "Enregistrer la version", "Imprimer la copie", "Aide"),
        ("Lección", "Abrir carpeta", "Elegir foto", "Aplicar filtro",
         "Mostrar panel", "Guardar versión", "Imprimir copia", "Ayuda"),
        ("Lição", "Abrir pasta", "Escolher fotografia", "Aplicar filtro",
         "Mostrar painel", "Guardar versão", "Imprimir cópia", "Ajuda"),
        ("Leçon", "Ouvrir le répertoire", "Choisir la photo", "Appliquer le filtre",
         "Afficher le volet", "Sauvegarder la version", "Imprimer la copie", "Aide"),
        ("Lección", "Abrir carpeta", "Seleccionar foto", "Aplicar filtro",
         "Ver panel", "Guardar versión", "Imprimir copia", "Ayuda"),
        ("Lição", "Abrir pasta", "Escolher foto", "Aplicar filtro",
         "Exibir painel", "Salvar versão", "Imprimir cópia", "Ajuda"),
    )
    return tuple((f"{{app}} · {row[0]} {number}", *(f"{w} {number}" for w in row[1:7]),
                  f"{row[7]} · {{app}}") for row in words)


def _initial(rng, lessons):
    edition = rng.randrange(10, 100)
    names = ("Atelier", "Taller", "Oficina", "Atelier Nord", "Taller Norte", "Estúdio Sul")
    values = [f"{name} {edition}" for name in names]
    for lesson in lessons:
        for j, source in enumerate(lesson[0]):
            values.append(None if j in (4, 6) and not rng.randrange(8) else source)
            for lang in range(_LANGS):
                local = lesson[lang + 1][j]
                record = rng.randrange(12)
                if record < (2 if lang < 3 else 6):
                    values.extend((None, None))
                else:
                    based_on = source + " (v1)" if record == 11 else source
                    values.extend((based_on, local.encode("utf-8")))
                patch = rng.randrange(12)
                if patch < 3:
                    based_on = source + " (v1)" if patch == 2 else source
                    values.extend((based_on, "" if patch == 0 and j == 6 else "→ " + local))
                else:
                    values.extend((None, None))
    return tuple(values)


def cases(seed: int):
    rng = Random(seed)
    lessons = [_lesson(i + 1) for i in range(_SECTIONS)]
    initial = _initial(rng, lessons)
    frames = []
    # A catalogue import pass and a reverse editorial pass, three sections per view.
    for tick in range(116):
        start = tick if tick < 58 else 115 - tick
        section, lang = start + rng.randrange(3), rng.randrange(_LANGS)
        lesson = lessons[section]
        first = _LANGS + section * _PAGE
        edits = {}
        if 0 < tick < 58:
            for j, source in enumerate(lesson[0]):
                pos = first + j * _ROW + 1 + 4 * lang
                edits[pos] = source
                edits[pos + 1] = lesson[lang + 1][j].encode("utf-8")
        elif tick >= 58:
            j = rng.randrange(_LINES)
            pos = first + j * _ROW + 3 + 4 * lang
            if tick % 4:
                edits[pos] = lesson[0][j]
                edits[pos + 1] = "" if j == 6 else "• " + lesson[lang + 1][j]
            else:
                edits[pos] = edits[pos + 1] = None
        if tick and tick % 9 == 0:
            # A changed caption makes old imports and replacements stale.
            j = rng.randrange(1, 7)
            edits[first + j * _ROW] = lesson[0][j] + " (v2)"
        if tick in (27, 83):
            edits[lang] = initial[lang] + " Plus"

        page = ()
        if tick % 29 != 15:
            panel = _END + start * 4 * _LANGS
            overview = tuple(range(panel, panel + 3 * 4 * _LANGS))
            detail = tuple(first + j * _ROW + k for j in range(_LINES)
                           for k in (0, 1 + lang, 7 + lang, 13 + lang, 19 + lang))
            focus = _END + 4 * (section * _LANGS + lang)
            page = overview + detail + tuple(range(focus, focus + 4))
        frames.append((edits, page))
    return {"handbook-localization": (initial, _COUNT, _compute, frames)}
