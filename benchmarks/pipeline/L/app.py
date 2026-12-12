"""Live preview of a multilingual help centre's navigation menu."""

from functools import partial
from json import JSONEncoder
from operator import itemgetter
from random import Random
from unicodedata import normalize


_SECTIONS = (
    ("Notebooks", "Carnets", "ノートブック"),
    ("Folders", "Dossiers", "フォルダー"),
    ("Boards", "Tableaux", "ボード"),
    ("Events", "Événements", "イベント"),
    ("Templates", "Modèles", "テンプレート"),
    ("Lists", "Listes", "リスト"),
    ("Pages", "Pages", "ページ"),
    ("Forms", "Formulaires", "フォーム"),
)
_ACTIONS = (
    ("Create", "Créer", "作成"),
    ("Rename", "Renommer", "名前の変更"),
    ("Duplicate", "Dupliquer", "複製"),
    ("Move", "Déplacer", "移動"),
    ("Share", "Partager", "共有"),
    ("Search", "Rechercher", "検索"),
    ("Export", "Exporter", "エクスポート"),
    ("Print", "Imprimer", "印刷"),
    ("Archive", "Archiver", "アーカイブ"),
    ("Restore", "Restaurer", "復元"),
)


def _layout():
    # Five controls, then three headings and ten five-field records per section.
    for i in range(len(_SECTIONS)):
        base = 5 + i * (3 + 5 * len(_ACTIONS))
        yield base, tuple((i * len(_ACTIONS) + j, base + 3 + 5 * j)
                          for j in range(len(_ACTIONS)))


def _titles(section, action):
    return (section[0] + " — " + action[0], section[1] + " — " + action[1],
            section[2] + "：" + action[2])


def _session(rng):
    # Language, filter, editor mode, selected article, day.
    data = [0, "", 0, None, 100]
    for section in _SECTIONS:
        data.extend(section)
        for action in _ACTIONS:
            en, fr, ja = _titles(section, action)
            data.extend((en, fr if rng.randrange(6) else None,
                         ja if rng.randrange(4) else None,
                         int(rng.randrange(5) == 0), rng.randint(84, 100)))

    frames = [{}]
    sections = list(_layout())
    rng.shuffle(sections)
    for visit, (base, articles) in enumerate(sections):
        locale, today = 1 + visit % 2, 101 + visit
        topic = data[base:base + 3]
        focus = rng.randrange(len(articles)) if visit else 0
        selected, pos = articles[focus]
        field = pos + locale
        title = _titles(topic, _ACTIONS[focus])[locale]
        suffix = " sur mobile" if locale == 1 else "（モバイル版）"
        term = normalize("NFD", _ACTIONS[focus][locale].upper())
        # Open a section, replace a translation, publish, search and preview.
        frames.extend([
            {0: locale, 2: 1, 3: selected, 4: today},
            {field: ""}, {field: title[:-1]}, {field: title},
            {field: title + suffix}, {field: title + suffix + " "},
            {pos + 3: 0, pos + 4: today},
            {1: term[:1]}, {1: term}, {1: term[:1]}, {1: ""},
            {2: 0}, {3: None},
        ])
        # The other translations arrive together from a section review.
        batch = {}
        for j, (_, row) in enumerate(articles):
            if j != focus:
                batch[row + locale] = _titles(topic, _ACTIONS[j])[locale]
                batch[row + 4] = today
        frames.append(batch)
    return tuple(data), frames


def _fold(text):
    return normalize("NFKC", text.strip()).casefold()


def _translation(locale, en, fr, ja):
    text = (en, fr, ja)[locale]
    return text.strip() if text else ""


def _resolve(local, english):
    return local or english.strip()


def _visible(text, query, draft, editor):
    return int((editor or not draft) and query in text)


def _recent(day, updated):
    return int(0 <= day - updated < 7)


def _selected(article, active):
    return int(article == active)


def _caption(visible, title, local, draft, recent, active):
    if not visible:
        return None
    return (("› " if active else "") + title + ("" if local else " [EN]")
            + (" ✎" if draft else "") + (" ★" if recent else ""))


def _count(*flags):
    return sum(flags)


def _heading(local, english, count):
    return f"{_resolve(local, english)} ({count})" if count else None


def case(seed: int):
    initial, frames = _session(Random(seed))
    nodes, targets, names = [], [], []

    def add(fn, *parents):
        nodes.append((fn, parents))
        return len(initial) + len(nodes) - 1

    query = add(_fold, 1)
    for base, articles in _layout():
        slug = initial[base + 1].lower()
        flags = []
        for action, (ordinal, row) in zip(_ACTIONS, articles):
            local = add(_translation, 0, row, row + 1, row + 2)
            title = add(_resolve, local, row)
            visible = add(_visible, add(_fold, title), query, row + 3, 2)
            fresh = add(_recent, 4, row + 4)
            active = add(partial(_selected, ordinal), 3)
            targets.append(add(_caption, visible, title, local, row + 3, fresh, active))
            names.append(slug + "/" + action[0].lower())
            flags.append(visible)
        label = add(_translation, 0, base, base + 1, base + 2)
        targets.append(add(_heading, label, base, add(_count, *flags)))
        names.append(slug)
    return initial, tuple(nodes), tuple(targets), tuple(names), frames


class _Preview:
    def __init__(self, initial, names):
        self.data = list(initial)
        self.sections = tuple(_layout())
        self.order = itemgetter(*sorted(range(len(names)), key=names.__getitem__))
        self.names = self.order(names)
        self.encode = JSONEncoder(ensure_ascii=True, separators=(",", ":"),
                                  allow_nan=False).encode

    def apply(self, edits):
        data = self.data
        for index, value in edits.items():
            data[index] = value
        locale, text, editor, active, day = data[:5]
        query = _fold(text)
        values = []
        for base, articles in self.sections:
            count = 0
            for ordinal, row in articles:
                draft = data[row + 3]
                if draft and not editor:
                    values.append(None)
                    continue
                raw = data[row + locale]
                local = raw.strip() if raw else ""
                title = local or data[row].strip()
                if query and query not in _fold(title):
                    values.append(None)
                    continue
                count += 1
                values.append(("› " if active == ordinal else "") + title
                              + ("" if local else " [EN]") + (" ✎" if draft else "")
                              + (" ★" if 0 <= day - data[row + 4] < 7 else ""))
            label = (data[base + locale] or "").strip() or data[base].strip()
            values.append(f"{label} ({count})" if count else None)
        rows = list(zip(self.names, self.order(values)))
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names):
    return _Preview(initial, names)
