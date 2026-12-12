"""Nested questions for an editor preview and a documentation release build."""

from html import escape
from random import Random


_SUBJECTS = (
    ("Pages", "Tables", "Images", "Links", "Labels", "Themes", "Files", "Templates"),
    ("Pages", "Tableaux", "Images", "Liens", "Étiquettes", "Thèmes", "Fichiers", "Modèles"),
    ("Páginas", "Tablas", "Imágenes", "Enlaces", "Etiquetas", "Temas", "Archivos", "Plantillas"),
)
_ACTIONS = (
    ("Create", "Find", "Open", "Rename", "Move", "Copy", "Share", "Delete",
     "Restore", "Print", "Import", "Export"),
    ("Créer", "Chercher", "Ouvrir", "Renommer", "Déplacer", "Copier", "Partager",
     "Supprimer", "Restaurer", "Imprimer", "Importer", "Exporter"),
    ("Crear", "Buscar", "Abrir", "Renombrar", "Mover", "Copiar", "Compartir",
     "Eliminar", "Restaurar", "Imprimir", "Importar", "Exportar"),
)
_N = 96
_WIDTH = 12


def _draws(seed):
    random = Random(seed).random

    def draw(size):
        return int(random() * size)

    return draw


def _title(lang, page):
    return _SUBJECTS[lang][page // _WIDTH] + " — " + _ACTIONS[lang][page % _WIDTH]


# Editor inputs are titles, paragraphs, publication flags, tip and reference
# selectors, shared tips and a draft preview switch.
_TIPS = 5 * _N
_DRAFTS = _TIPS + _WIDTH
# Questions are escaped tips, page links, chapter menus, articles and full pages.
_LINK = _WIDTH
_MENU = _LINK + _N
_ARTICLE = _MENU + 8
_PAGE = _ARTICLE + _N


def _preview(q, read, ask):
    if q < _LINK:
        return "<aside>" + escape(read(_TIPS + q)) + "</aside>"
    if q < _MENU:
        p = q - _LINK
        if not read(2 * _N + p) and not read(_DRAFTS):
            return None
        return f'<a href="p{p}.html">{escape(read(p))}</a>'
    if q < _ARTICLE:
        first = _WIDTH * (q - _MENU)
        links = (ask(_LINK + i) for i in range(first, first + _WIDTH))
        return "<nav>" + " ".join(link for link in links if link) + "</nav>"
    if q < _PAGE:
        p = q - _ARTICLE
        link = ask(_LINK + p)
        if link is None:
            return None
        text = f"<h1>{link}</h1><p>{escape(read(_N + p))}</p>"
        tip = read(3 * _N + p)
        if tip is not None:
            text += ask(tip)
        ref = read(4 * _N + p)
        if ref is not None:
            other = ask(_LINK + ref)
            if other is not None:
                text += f"<p>See also {other}</p>"
        return text
    p = q - _PAGE
    article = ask(_ARTICLE + p)
    return None if article is None else ask(_MENU + p // _WIDTH) + article


def _editor(seed):
    draw = _draws(seed)
    titles = [_title(0, i) for i in range(_N)]
    text = [f'Choose "{_ACTIONS[0][i % _WIDTH]}" from the toolbar.' for i in range(_N)]
    drafts = [g * _WIDTH + draw(_WIDTH) for g in range(8)]
    public = [int(i not in drafts) for i in range(_N)]
    includes = [draw(_WIDTH) if draw(4) else None for _ in range(_N)]
    refs = [(i + 1 + draw(_N - 1)) % _N if draw(3) else None for i in range(_N)]
    tips = [f"Use the {action} shortcut." for action in _ACTIONS[0]]
    initial = tuple(titles + text + public + includes + refs + tips + [1])

    frames = []
    full = tuple(range(_PAGE, _PAGE + _N)) + tuple(range(_MENU, _ARTICLE))
    for group, p in enumerate(drafts):
        first = group * _WIDTH
        neighbor = first + (p + 1) % _WIDTH
        tip = p % _WIDTH
        start = max(0, min(group - 1, 5)) * _WIDTH
        local = (_PAGE + p, _MENU + group) + tuple(range(_PAGE + start, _PAGE + start + 36))
        printing = tuple(range(_ARTICLE + first, _ARTICLE + first + _WIDTH))
        action = _ACTIONS[0][tip]
        # A section edit, a saved include, a public check and eventual publication.
        steps = (
            {} if not group else {_DRAFTS: 1},
            {_N + p: f'Open the menu and select "{action}".'},
            {p: titles[p] + " & options"},
            {4 * _N + p: (p + _WIDTH) % _N},
            {3 * _N + p: tip},
            {_TIPS + tip: f'Use the "More" menu to find {action}.'},
            {4 * _N + neighbor: p},
            {_DRAFTS: 0},
            {_N + p: f'Choose "{action}" and confirm your changes.'},
            {2 * _N + p: 1},
            {4 * _N + p: neighbor},
            {},
        )
        for step, edits in enumerate(steps):
            if step == 5:
                requests = ()
            elif step == 11:
                requests = full
            else:
                requests = local + printing if step in (0, 4, 7, 10) else local
            frames.append((edits, requests))
    return initial, _PAGE + _N, _preview, frames


# Three language packs contain 96 titles and 12 shared menu tips each.
_PACK = _N + _WIDTH
_MASK = 3 * _PACK
_INCLUDE = _MASK + _N
_RELATED = _INCLUDE + _N
_CHANNEL = _RELATED + _N
_LANG = _CHANNEL + 1
# Questions are resolved resources, visible titles, search records and issue flags.
_VISIBLE = _PACK
_INDEX = _VISIBLE + _N
_FLAGS = _INDEX + _N


def _release(q, read, ask):
    if q < _VISIBLE:
        word = read(read(_LANG) * _PACK + q)
        return read(q) if word is None else word
    if q < _INDEX:
        p = q - _VISIBLE
        return ask(p) if read(_MASK + p) & read(_CHANNEL) else None

    p = q - (_INDEX if q < _FLAGS else _FLAGS)
    title = ask(_VISIBLE + p)
    if title is None:
        return None
    tip = read(_INCLUDE + p)
    ref = read(_RELATED + p)
    related = ask(_VISIBLE + ref) if ref is not None else None
    if q < _FLAGS:
        note = ask(_N + tip) if tip is not None else None
        return " ".join(s for s in (title, note, related) if s).casefold().encode("utf-8")

    # The checker needs the presence of source text even if fallback text matches.
    base = read(_LANG) * _PACK
    flags = int(read(base + p) is None)
    if tip is not None and read(base + _N + tip) is None:
        flags |= 2
    if ref is not None and related is None:
        flags |= 4
    return flags


def _matrix(seed):
    draw = _draws(seed)
    words = []
    for lang in range(3):
        pack = [_title(lang, p) for p in range(_N)]
        menu = "Menú" if lang == 2 else "Menu"
        pack.extend(menu + " · " + action for action in _ACTIONS[lang])
        if lang:
            for i in range(_PACK):
                if not draw(5):
                    pack[i] = None
            pack[_N + lang] = ""
        words.extend(pack)
    masks = [1 + draw(7) for _ in range(_N)]
    tips = [draw(_WIDTH) if draw(4) else None for _ in range(_N)]
    refs = [(i + 1 + draw(_N - 1)) % _N if draw(4) else None for i in range(_N)]
    initial = tuple(words + masks + tips + refs + [1, 0])

    frames = []
    index = tuple(range(_INDEX, _FLAGS))
    for revision in range(9):
        patch = {}
        section = revision % 8 * _WIDTH
        if revision:
            p = section + draw(_WIDTH)
            lang = 1 + draw(2)
            patch = {_MASK + p: 7, _INCLUDE + p: p % _WIDTH,
                     _RELATED + p: (p + _WIDTH) % _N, lang * _PACK + p: _title(lang, p)}
        for channel in (1, 2, 4):
            for lang in range(3):
                edits = dict(patch) if channel == 1 and lang == 0 else {}
                if frames:
                    edits[_LANG] = lang
                    if lang == 0:
                        edits[_CHANNEL] = channel
                review = range(_N) if lang else range(section, section + _WIDTH)
                frames.append((edits, index + tuple(_FLAGS + i for i in review)))
    return initial, _FLAGS + _N, _release, frames


def cases(seed: int) -> dict[str, tuple]:
    return {"editor-preview": _editor(seed), "release-matrix": _matrix(seed)}
