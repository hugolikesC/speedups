"""Check both publication orders and compare every answer with a separate calculation."""
from itertools import groupby
from random import Random
import re

import cases


def _archive_reference(posts):
    order = sorted(posts, key=lambda name: posts[name][2], reverse=True)
    months = [list(group) for _, group in groupby(order, key=lambda name: posts[name][0])]
    assert len(months) == 18 and all(30 <= len(month) <= 55 for month in months)
    # The generator's limited alphabet lets us check decomposition by substitution.
    accents = str.maketrans({"é": "e", "ñ": "n", "è": "e", "î": "i"})
    expected = {}
    for name, (date, title, serial) in posts.items():
        words = re.findall("[a-z0-9]+", title.lower().translate(accents))
        expected[name] = "/recipes/" + date + "/" + "-".join(words + [str(serial)]) + "/"
    assert len(set(expected.values())) == len(posts)
    return months, expected


def _handbook_reference(labels):
    top = ["contents", "glossary", "resources"]
    bottom = ["access", "credits"]
    sections = [s for s in labels if "/" not in s and s not in top + bottom]
    assert len(sections) == 8
    pages = []
    for section in sections:
        docs = [s for s in labels if s.startswith(section + "/")]
        assert 7 <= len(docs) <= 11
        for i, current in enumerate(docs):
            targets = top + [section]
            targets.extend(s for s in docs if s != current)
            targets.extend(s for j, s in enumerate(docs) if abs(j - i) == 1)
            pages.append(targets + bottom)
    expected = {}
    for name, text in labels.items():
        assert re.fullmatch("[a-z]+(/[a-z]+)?", name)
        literal = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        expected[name] = '<a href="/guide/' + name + '/">' + literal + '</a>'
    return pages, expected


def _check(seed):
    streams = list(cases.cases(seed))
    assert all(type(stream) is tuple and len(stream) == 3 for stream in streams)
    assert [stream[0] for stream in streams] == ["k-recipe-permalinks", "k-handbook-links"]
    source = Random(seed)
    for stream, build, reference in zip(streams, (cases._archive, cases._handbook),
                                        (_archive_reference, _handbook_reference)):
        name, evaluate, batches = stream
        records, _ = build(Random(source.getrandbits(64)))
        order, expected = reference(records)
        assert type(name) is str and type(batches) is list and len(batches) > 1
        assert all(type(batch) is list and batch for batch in batches)
        assert len(set(map(id, batches))) == len(batches)
        ids = [k for batch in batches for k in batch]
        assert 450 <= len(ids) <= 1800 and all(type(k) is str for k in ids)
        assert len(set(map(id, ids))) == len(ids)
        assert set(ids) == set(records) and batches == order
        for sequence in (ids, reversed(ids)):
            for key in sequence:
                answer = evaluate(key)
                assert type(answer) is str and answer == expected[key]
        assert evaluate("unpublished") is None and batches == order


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for these checks")
    for seed in (325741, 918353):
        _check(seed)
    print("Both applications passed for both seeds.")
