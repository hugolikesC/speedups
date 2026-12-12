"""Synthetic software localization builds and placeholder diagnostics."""

from html import escape
from itertools import compress
from json.encoder import encode_basestring_ascii as _quote
from operator import itemgetter, ne
from random import Random


class _PhaseWriter:
    """Write one uppercase ASCII status letter into each quoted value slot."""

    def __init__(self, names):
        order = sorted(range(len(names)), key=names.__getitem__)
        self.gather = None if order == list(range(len(names))) else itemgetter(*order)
        keys = [_quote(names[i]) for i in order]
        self.buffer = bytearray("[[" + '," "],['.join(keys) + '," "]]\n', "ascii")
        width = len(keys[0])
        if all(len(key) == width for key in keys):
            # First letter follows [[key," and rows start width + 7 bytes apart.
            self.slots = slice(width + 4, None, width + 7)
        else:
            self.slots = None
            self.offsets = []
            start = 0
            for key in keys:
                self.offsets.append(start + len(key) + 4)
                start += len(key) + 7

    def encode(self, values):
        if self.gather:
            values = self.gather(values)
        letters = "".join(values).encode("ascii")
        if self.slots is not None:
            self.buffer[self.slots] = letters
        else:
            for i, letter in zip(self.offsets, letters):
                self.buffer[i] = letter
        return bytes(self.buffer)


class _IssueWriter:
    """Update just the changed string or null rows in an ordered report."""

    def __init__(self, names):
        self.fields = [None] * len(names)
        for rank, i in enumerate(sorted(range(len(names)), key=names.__getitem__)):
            prefix = ("],[" if rank else "[[") + _quote(names[i]) + ","
            self.fields[i] = (i, rank, prefix, (prefix + "null").encode("ascii"))
        self.rows = [b""] * len(names) + [b"]]\n"]
        self.previous = None

    def encode(self, values):
        old = self.previous
        if values == old:
            return self.reply
        changed = self.fields if old is None else compress(self.fields, map(ne, old, values))
        for i, rank, prefix, clear in changed:
            text = values[i]
            self.rows[rank] = clear if text is None else (prefix + _quote(text)).encode("ascii")
        self.previous = values
        self.reply = b"".join(self.rows)
        return self.reply


_LOCALES = ("ar-EG", "de-DE", "es-ES", "fi-FI", "fr-FR", "it-IT", "ja-JP", "ko-KR",
            "nl-NL", "pl-PL", "pt-BR", "zh-TW")
_MODULES = ("core", "data", "edit", "file", "form", "help", "home", "list",
            "mail", "menu", "note", "page", "sync", "task", "team", "view")


def _builds(rng):
    names = tuple(lang + "/" + module for lang in _LOCALES for module in _MODULES)
    frames = []
    for _ in range(18):
        touched = set(rng.sample(_MODULES, rng.randint(10, len(_MODULES))))
        tracks = []
        for _ in _LOCALES:
            for module in _MODULES:
                if module not in touched:
                    tracks.append("SSSSSS")  # Skip unchanged source.
                else:
                    outcome = rng.randrange(24)
                    if outcome < 3:
                        tracks.append("QMUUUU")  # Untranslated after merge.
                    elif outcome < 5:
                        tracks.append("QMVXXX")  # Variable check failed.
                    elif outcome == 5:
                        tracks.append("QMVHEE")  # Markup check failed.
                    else:
                        tracks.append("QMVHCP")  # Catalogue compiled and passed.
        frames.extend(zip(*tracks))
    return names, frames, _PhaseWriter


_LANGUAGES = (
    ("fr", "La traduction doit conserver le paramètre"),
    ("es", "La traducción debe conservar el parámetro"),
    ("ja", "次の変数を翻訳文に残してください。"),
    ("ar", "يجب أن تحتفظ الترجمة بالمتغير"),
)

# Resource ID, required variable, English source, then four translations.
_MESSAGES = (
    ("file.rename", "{file}", 'Rename <b>{file}</b>?',
     'Renommer <b>{file}</b> ?', '¿Renombrar <b>{file}</b>?',
     '<b>{file}</b> の名前を変更しますか？', 'هل تريد تغيير اسم <b>{file}</b>؟'),
    ("help.open", "{url}", '<a href="{url}">Help & support</a>',
     '<a href="{url}">Aide & assistance</a>', '<a href="{url}">Ayuda y soporte</a>',
     '<a href="{url}">ヘルプとサポート</a>', '<a href="{url}">المساعدة والدعم</a>'),
    ("report.title", "{year}", "Report for {year}",
     "Rapport de {year}", "Informe de {year}", "{year}年の報告書", "تقرير عام {year}"),
    ("search.result", "{term}", 'Search for "{term}"',
     'Rechercher « {term} »', 'Buscar «{term}»', '「{term}」を検索', 'البحث عن «{term}»'),
    ("export.path", "{name}", r"Export to docs\{name}.md",
     r"Exporter vers docs\{name}.md", r"Exportar a docs\{name}.md",
     r"docs\{name}.md に書き出す", r"تصدير إلى docs\{name}.md"),
    ("table.row", "{row}", "Go to row {row}",
     "Aller à la ligne {row}", "Ir a la fila {row}", "{row}行目へ移動", "انتقل إلى الصف {row}"),
    ("image.alt", "{title}", '<img alt="{title}">',
     '<img alt="Photo de {title}">', '<img alt="Foto de {title}">',
     '<img alt="写真「{title}」">', '<img alt="صورة {title}">'),
    ("menu.return", "{page}", 'Return to "{page}"',
     'Revenir à « {page} »', 'Volver a «{page}»', '「{page}」に戻る', 'العودة إلى «{page}»'),
    ("editor.zoom", "{level}", "Zoom to {level}%",
     "Zoom à {level} %", "Ampliar al {level} %", "{level}% に拡大", "تكبير إلى {level}٪"),
    ("list.more", "{count}", "Show {count} more items",
     "Afficher {count} autres éléments", "Mostrar {count} elementos más",
     "さらに{count}件を表示", "عرض {count} من العناصر الأخرى"),
    ("save.failure", "{folder}", "Can't save in {folder}",
     "Impossible d’enregistrer dans {folder}", "No se puede guardar en {folder}",
     "{folder} に保存できません", "تعذر الحفظ في {folder}"),
    ("sync.end", "{time}", "Last sync at {time}",
     "Dernière synchronisation à {time}", "Última sincronización a las {time}",
     "最終同期は{time}です", "آخر مزامنة في {time}"),
)


def _diagnostic(language, message, fault):
    lang, warning = _LANGUAGES[language]
    _, token, source, *translations = message
    replacement = (token, "…", "{value}", token[:-1])[fault]
    actual = translations[language].replace(token, replacement)
    if actual.count(token) == source.count(token):
        return None
    return (f'<p lang="{lang}">{warning} <code>{token}</code></p>\n'
            f'<pre lang="en">{escape(source)}</pre>\n'
            f'<pre lang="{lang}">{escape(actual)}</pre>')


def _reviews(rng):
    fields = [(i, message) for i in range(len(_LANGUAGES)) for message in _MESSAGES]
    names = tuple(msg[0] + "/" + _LANGUAGES[i][0] for i, msg in fields)
    faults = [rng.choice((0, 0, 0, 1, 2, 3)) for _ in fields]
    frames = []

    def report():
        frames.append(tuple(_diagnostic(lang, msg, fault)
                            for (lang, msg), fault in zip(fields, faults)))

    report()
    width = len(_MESSAGES)
    for _ in range(3):
        for language in rng.sample(range(len(_LANGUAGES)), len(_LANGUAGES)):
            start = language * width
            batch = rng.sample(range(start, start + width), 6)
            for i in batch:
                faults[i] = faults[i] % 3 + 1 if faults[i] else rng.randint(1, 3)
            report()
            # A first correction still fails the variable check.
            faults[batch[0]] = faults[batch[0]] % 3 + 1
            report()
            for i in batch[:4]:
                faults[i] = 0
                report()
            report()  # Recheck while two entries await review.
    return names, frames, _IssueWriter


def cases(seed: int) -> dict[str, tuple]:
    return {
        "catalogue-build-phases": _builds(Random(seed)),
        "placeholder-review": _reviews(Random(seed)),
    }
