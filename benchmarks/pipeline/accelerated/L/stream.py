"""Accessible control labels for a multilingual document editor."""

from json.encoder import encode_basestring_ascii as _quote
from operator import itemgetter
from random import Random


def _layout(names):
    order = sorted(range(len(names)), key=names.__getitem__)
    gather = None if order == list(range(len(names))) else itemgetter(*order)
    prefixes = [("],[" if j else "[[") + _quote(names[i]) + ","
                for j, i in enumerate(order)]
    return gather, prefixes, "]]\n" if names else "[]\n"


class _PreviewWriter:
    """Fill a fixed layout with an entire new set of strings at once."""

    def __init__(self, names):
        self.gather, prefixes, end = _layout(names)
        self.template = [""] * (2 * len(names) + 1)
        self.template[:-1:2] = prefixes
        self.template[-1] = end

    def encode(self, values):
        if self.gather:
            values = self.gather(values)
        parts = self.template.copy()
        parts[1::2] = map(_quote, values)
        return "".join(parts).encode("ascii")


class _CommentWriter:
    """Retain the last rows and their encoded groups, in sorted name order."""

    def __init__(self, names):
        self.gather, self.prefixes, end = _layout(names)
        n = len(names)
        self.ranges = [(i, min(i + 16, n)) for i in range(0, n, 16)]
        self.groups = [None] * len(self.ranges)
        self.rows = [""] * n
        self.blocks = [b""] * len(self.ranges) + [end.encode("ascii")]
        self.previous = None

    def encode(self, values):
        if self.gather:
            values = self.gather(values)
        old = self.previous
        if values == old:
            return self.reply
        for j, (start, stop) in enumerate(self.ranges):
            group = values[start:stop]
            if group == self.groups[j]:
                continue
            for i in range(start, stop):
                if old is None or values[i] != old[i]:
                    self.rows[i] = self.prefixes[i] + _quote(values[i])
            self.groups[j] = group
            self.blocks[j] = "".join(self.rows[start:stop]).encode("ascii")
        self.previous = values
        self.reply = b"".join(self.blocks)
        return self.reply


# Literal glossary changes in a mixed-language document.
_CHANGES = (
    ('"Next"', '“Continue”'),
    ("Cafe\u0301", "Café"),
    ("図 1", "図１"),
    (r"Help\Start", r"Help\Quick start"),
    ("Enregistrer\nsous", "Enregistrer sous…"),
    ("開く...", "開く…"),
    ("{file}", '“{document}”'),
    ("Aperçu\tPDF", "Aperçu du PDF"),
    ("拡大", "拡大 🔍"),
    ("Next page", "الصفحة التالية"),
    ("Retour", "Précédent"),
    ("次へ", "次のページへ"),
)

# Jump, reply, resolve, reopen and focus suffix in each interface language.
_COMMENTS = (
    ("Comment {n} on “{text}”", "Reply to comment {n}", "Resolve comment {n}",
     "Reopen comment {n}", " (current)"),
    ("Commentaire {n} sur « {text} »", "Répondre au commentaire {n}",
     "Résoudre le commentaire {n}", "Rouvrir le commentaire {n}", " (actuel)"),
    ("コメント{n}の位置へ：「{text}」", "コメント{n}に返信",
     "コメント{n}を解決", "コメント{n}を再開", "（現在の項目）"),
)


def _comments(rng):
    names = tuple(f"comment/{i:02d}/{key}" for i in range(1, 41)
                  for key in ("jump", "reply", "toggle"))
    anchors = [rng.choice(_CHANGES) for _ in range(40)]
    revised = [0] * 40
    resolved = [0] * len(anchors)  # The review queue starts with open threads.
    frames = []

    def draw(labels, focus):
        jump, reply, close, reopen, current = labels
        values = []
        for i, versions in enumerate(anchors):
            title = jump.format(n=i + 1, text=versions[revised[i]])
            toggle = reopen if resolved[i] else close
            values.extend((title + current if i == focus else title,
                           reply.format(n=i + 1), toggle.format(n=i + 1)))
        frames.append(tuple(values))

    for language in (0, 1, 2, 0):
        labels = _COMMENTS[language]
        for visit, focus in enumerate(rng.sample(range(40), 9)):
            draw(labels, focus)
            revised[focus] ^= 1
            draw(labels, focus)
            resolved[focus] ^= 1
            draw(labels, focus)
            if visit % 3 == 2:
                draw(labels, focus)  # Typing a reply leaves its button names intact.
    return names, frames, _CommentWriter


_RESULTS = (
    ("Line {n}, current text: ", "Line {n}, replacement: ", ("Button", "Menu", "Tip")),
    ("Ligne {n}, texte actuel : ", "Ligne {n}, remplacement : ", ("Bouton", "Menu", "Aide")),
    ("{n}行目、元の文：", "{n}行目、置換後：", ("ボタン", "メニュー", "ヒント")),
)


def _replacements(rng):
    names = tuple(f"match/{i:02d}/{key}" for i in range(1, 33)
                  for key in ("current", "replacement"))
    frames = []
    for job, (needle, change) in enumerate(_CHANGES):
        original, preview, contexts = _RESULTS[job % 3]
        line = rng.randint(1, 300)
        for page in range(5):
            matches = []
            for _ in range(32):
                line += rng.randint(1, 15)
                matches.append((line, rng.choice(contexts) + " — " + needle))
            # An empty replacement previews deletion before the first change.
            for replacement in (("", change) if page == 0 else (change,)):
                values = []
                for number, text in matches:
                    values.extend((original.format(n=number) + text,
                                   preview.format(n=number) + text.replace(needle, replacement, 1)))
                frames.append(tuple(values))
    return names, frames, _PreviewWriter


def cases(seed: int) -> dict[str, tuple]:
    return {
        "comment-controls": _comments(Random(seed)),
        "replacement-preview": _replacements(Random(seed)),
    }
