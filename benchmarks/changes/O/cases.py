"""Two generated edit journals for HTML and localized status previews."""

from html import escape
from random import Random


def _guide_page(request, read):
    page = "page/" + request + "/"

    def text(key):
        value = read(key)
        return escape(value) if type(value) is str else ""

    def notice(folder):
        value = read(folder + "notice")
        if type(value) is not str or not value:
            return ""
        return f'<p><strong>{text("notice-label")}</strong> {escape(value)}</p>'

    def visitor_card():
        area = read(page + "area")
        prefix = "area/" + (area if type(area) is str else "general") + "/"
        version = "draft/" if read(prefix + "revision") == "draft" else "live/"
        folder = prefix + version
        return (f'<aside><h2>{text(prefix + "name")}</h2>'
                f'<p>{text(folder + "hours")}</p>{notice(folder)}</aside>')

    return (f'<title>{text(page + "title")} | {text("site")}</title>'
            f'<article><h1>{text(page + "title")}</h1>'
            f'<p>{text(page + "body")}</p>{visitor_card()}</article>')


def _includes(seed):
    rng = Random(seed)
    areas = ("Pond", "Orchard", "Glasshouse", "Meadow")
    pages = [f"walk-{i + 1}" for i in range(16)]
    initial = {"site": "Garden walks", "notice-label": "Visitor update"}
    for area in areas:
        prefix = "area/" + area + "/"
        initial[prefix + "name"] = area + " access"
        initial[prefix + "revision"] = "live"
        for version in ("live/", "draft/"):
            initial[prefix + version + "hours"] = "Open 09:00 to 17:00"
    for i, request in enumerate(pages):
        page = "page/" + request + "/"
        area = areas[i % len(areas)]
        initial[page + "area"] = area
        initial[page + "title"] = f"{area} walk {i // 4 + 1}"
        initial[page + "body"] = f"Start at marker {i + 1} and follow the blue arrows."

    # Switch to an identical draft. Only edits in the newly selected card matter.
    note = "Bridge closed. Use the café & east gate route."
    edits = [
        {},
        {"area/Pond/revision": "draft"},
        {"area/Pond/live/hours": "Open 10:00 to 17:00"},
        {"area/Pond/draft/hours": "Open 09:00 to 16:00"},
        {"area/Pond/draft/notice": note},
        {"area/Pond/draft/notice": note},
        {"area/Pond/draft/notice": None},
        {"area/Pond/draft/notice": None},
    ]
    for i in range(48):
        page = "page/" + rng.choice(pages) + "/"
        area = "area/" + rng.choice(areas) + "/"
        mode = rng.randrange(10)
        if mode < 6:
            body = f"Follow marker {i + 2} to the {rng.choice(areas)} viewing point."
            change = {page + "body": body}
        elif mode == 6:
            change = {page + "area": rng.choice(areas)}
        elif mode == 7:
            change = {area + "revision": rng.choice(("live", "draft"))}
        else:
            version = rng.choice(("live/", "draft/"))
            change = {area + version + "notice": rng.choice((note, None, "Stay on the marked path."))}
        edits.append(change)
    edits.append({"site": "Paths & gardens", "notice-label": "Route update"})
    return "o-includes", _guide_page, initial, [(delta, pages.copy()) for delta in edits]


def _message(request, read):
    locale, _, name = request.partition("/")
    if not locale or not name or "/" in name:
        return None
    template = read(f"text/{locale}/{name}")
    if type(template) is not str:
        parent = read("base/" + locale)
        if type(parent) is str and parent:
            template = read(f"text/{parent}/{name}")
        if type(template) is not str:
            template = read("text/default/" + name)
    if type(template) is not str:
        return None
    if "{count}" not in template:
        return template
    n = read("count/" + name)
    count = str(n) if type(n) is int and 0 <= n <= 999999 else "?"
    return template.replace("{count}", count)


def _catalog(seed):
    rng = Random(seed)
    locales = ("fr-BE", "fr-CA", "fr-CH", "fr-FR", "es-AR", "es-ES", "es-MX", "es-PE")
    labels = (
        ("queued", "Queued", "En attente", "En cola"),
        ("held", "On hold", "En pause", "En pausa"),
        ("printing", "Printing", "En impression", "Imprimiendo"),
        ("done", "Complete", "Terminés", "Completados"),
        ("retry", "Retries", "Nouvelles tentatives", "Reintentos"),
        ("failed", "Failed", "En erreur", "Fallidos"),
        ("low", "Low toner", "Toner faible", "Tóner bajo"),
        ("offline", "Offline", "Hors ligne", "Sin conexión"),
        ("jam", "Paper jams", "Bourrages", "Atascos"),
        ("ready", "Ready", "Prêts", "Listos"),
    )
    initial = {"base/" + locale: locale[:2] for locale in locales}
    initial.update({"text/default/title": "Print status", "text/fr/title": "Impression",
                    "text/es/title": "Impresión"})
    names = [row[0] for row in labels]
    for name, en, fr, es in labels:
        initial["count/" + name] = rng.randrange(100)
        for language, label in (("default", en), ("fr", fr), ("es", es)):
            initial[f"text/{language}/{name}"] = label + " ({count})"

    board = [f"{loc}/{key}" for loc in locales for key in names + ["title", "notice"]]
    frames = [({}, board.copy())]
    for locale in rng.sample(locales, len(locales)):
        language = locale[:2]
        name = rng.choice(names)
        focus = locale + "/" + name
        override = "text/" + focus
        notice = f"text/{locale}/notice"
        base = "base/" + locale
        source = initial[f"text/{language}/{name}"]
        # A translation editor tests imported, approved, compact, hidden and
        # default versions of a single card while live counters keep changing.
        for delta in (
            {override: source.encode("utf-8")},
            {override: source},
            {override: source.replace(" ({count})", " · {count}"), notice: "⚠"},
            {override: "", notice: ""},
            {override: None, base: None, notice: None},
        ):
            for counter in rng.sample(names, 7):
                delta["count/" + counter] = rng.randrange(100) if rng.randrange(20) else None
            frames.append((delta, board + [focus]))  # Board and selected card.
        frames.append(({base: language, notice: None}, []))  # Reset between previews.
    frames.append(({}, board.copy()))
    return "o-catalog", _message, initial, frames


def cases(seed):
    """Yield (name, evaluate, initial, frames_list) for each independent stream."""
    yield _includes(seed)
    yield _catalog(seed)
