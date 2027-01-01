"""Literal matches may start or end inside a UTF-8 character.

These fixtures shift punctuation across scan alignments, split symbols at
file boundaries and contrast composed and decomposed spellings. Repeated
punctuation gives many near matches before the last distinguishing byte.
"""

from random import Random


def cases(seed):
    rng = Random(seed)

    def mixed(terms):
        rng.shuffle(terms)
        return tuple(terms)

    marks = [ch.encode() for ch in "“”‘’—–‒…‧•‥‼⁇⁈⁉※。、「」！？：；"]
    rng.shuffle(marks)
    pairs = [a + b":" + b for a, b in zip(marks, marks[1:] + marks[:1])]
    text = b" ".join(pairs) * 74
    terms = [t for p in pairs for t in (p, p[1:], p[:-1], p[1:-1], p[:3] + b";" + p[4:])]
    yield tuple(b"." * shift + text for shift in range(3)), mixed(terms)

    # Only joining adjacent files would complete the four-byte characters.
    icons = [chr(0x1F300 + i).encode() for i in rng.sample(range(384), 9)]
    pad = b"(!?) " * 120
    files, terms = [], []
    for icon in icons:
        for cut in (1, 2, 3):
            left, right = b"(" + icon[:cut], icon[cut:] + b")"
            files.extend((pad + left, right + pad))
            terms.extend((left, right, icon, left + right, icon[-1:]))
        files.append(b"")
    yield tuple(files), mixed(terms)

    labels = ("café", "cafe\u0301", "naïve", "nai\u0308ve", "crème", "cre\u0300me",
              "piñata", "pin\u0303ata", "façade", "fac\u0327ade", "résumé", "re\u0301sume\u0301")
    quotes = ["«»", "“”", "‘’", "()", "[]", "{}", "<>", "「」", "【】", "‹›", "''", '""']
    files, terms = [], []
    for label in labels:
        variants = [(a + label + b).encode() for a, b in quotes]
        line = b" ".join(rng.sample(variants, 6)) + b" "
        files.append((line * 64)[:2700])
        terms.extend(t for v in variants for t in (v, v[1:], v[:-1]))
    yield tuple(files), mixed(terms)

    # The two marks differ only in their last byte. Every short window
    # recurs frequently, but the distance between the marks matters.
    a, b = rng.sample([m for m in marks if m.startswith(b"\xe2\x80")], 2)
    run = (a * 8 + b) * 768
    gaps = [b + a * i + b for i in range(1, 185)]
    suffixes = [a * i + b for i in range(1, 17)]
    yield (b + run, run[1:], run + gaps[-1]), mixed(gaps + suffixes + gaps[:8])

    # Each term has 1,024 bytes. Its one distinct mark moves along the run.
    offsets = rng.sample(range(341), 60)
    words = [b"!" + a * i + b + a * (340 - i) for i in offsets]
    files = []
    for i, word in enumerate(words[:15]):
        files.extend((b"." * (i % 3) + word, word[1:], word[:-1]))
    yield tuple(files), mixed(words + [words[0], words[-1]])

    # A raw byte sits between two truncated character sequences.
    codes = [bytes([i]) for i in range(256) if i not in (10, 13)]
    rng.shuffle(codes)
    tags = [a[1:] + b":" + code + b";" + icons[0][:3] for code in codes]
    files = tuple(b"|".join(tags[i:192:8]) * 20 for i in range(8))
    terms = [t for c, tag in zip(codes, tags) for t in (c, tag, tag[-4:], tag[1:-1], c)]
    yield files, mixed(terms)
