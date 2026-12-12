"""Check the synthetic collection streams without running any cache."""

import random
import re
from itertools import groupby
from xml.etree import ElementTree as ET

import cases


def accession_answers(batches):
    assert len(batches) == 38
    answers = {}
    seen = set()
    for drawer in batches:
        before = len(seen)
        for mark, parts in groupby(drawer, key=lambda k: k.rsplit(".", 1)[0]):
            assert mark not in seen and re.fullmatch(r"[0-9]{4}[.][1-9][0-9]{0,2}", mark)
            seen.add(mark)
            year, lot = mark.split(".")
            assert 1980 <= int(year) <= 2009
            for index, key in enumerate(parts, 1):
                assert index <= 3 and key == f"{mark}.{index}"
                answers[key] = int(year + lot.zfill(3) + str(index))
        assert 12 <= len(seen) - before <= 15
    numeric = sorted(answers, key=lambda k: tuple(map(int, k.split("."))))
    assert sorted(answers, key=answers.get) == numeric
    return answers


def xml_label(key, record):
    if not record.approved:
        return None
    node = ET.Element("label", id=key)
    ET.SubElement(node, "title").text = record.title
    years = [record.first] if record.first == record.last else [record.first, record.last]
    ET.SubElement(node, "date").text = "–".join(map(str, years))
    ET.SubElement(node, "medium").text = record.medium
    ET.SubElement(node, "size").text = " × ".join(f"{d / 10:.1f}" for d in record.mm) + " cm"
    return ET.tostring(node, encoding="unicode")


def gallery_answers(seed, batches):
    records, rooms = cases._installation(seed)
    assert len(rooms) == 6 and len(batches) == 36
    assert {r.approved for r in records.values()} == {True, False}
    seen = []
    for index, room in enumerate(rooms):
        overview, *photos, final = batches[6 * index:6 * (index + 1)]
        assert len(room) == len(photos) == 4
        assert overview == [key for display in room for key in display]
        seen.extend(overview)
        for display, page in zip(room, photos):
            views = [(k, len(list(group))) for k, group in groupby(page)]
            assert views == [(k, 2 if len(records[k].mm) == 3 else 1) for k in display]
        guide = [display[0] for display in room]
        walls = [k for k in overview if len(records[k].mm) == 2]
        plinths = [k for k in overview if len(records[k].mm) == 3]
        assert final == guide + walls + plinths
    assert seen == list(records)
    return {k: xml_label(k, record) for k, record in records.items()}


def check(seed):
    streams = list(cases.cases(seed))
    replay = list(cases.cases(seed))
    names = ["c-accession-order", "c-gallery-proofs"]
    assert len(streams) == len(replay) == len(names)
    for expected, original, repeat in zip(names, streams, replay):
        assert type(original) is type(repeat) is tuple
        name, evaluate, batches = original
        other, again, copy = repeat
        assert type(name) is str and name == other == expected
        assert type(batches) is list and batches == copy and batches is not copy
        assert all(type(batch) is list and batch for batch in batches)
        assert all(a is not b for a, b in zip(batches, copy))
        keys = [k for batch in batches for k in batch]
        assert 450 <= len(keys) <= 1800 and all(type(k) is str for k in keys)
        assert len(set(map(id, keys))) == len(keys)
        answers = (accession_answers(batches) if name == names[0]
                   else gallery_answers(seed, batches))
        assert set(keys) == answers.keys()
        for key in keys:
            value = evaluate(key)
            assert type(value) is type(answers[key]) and value == answers[key]
        for batch in reversed(copy):
            for key in reversed(batch):
                for value in (evaluate(key), again(key)):
                    assert type(value) is type(answers[key]) and value == answers[key]
        print(seed, name, len(batches), "lists", len(keys), "requests", len(answers), "IDs")
    return [batches for _, _, batches in streams]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable the checks")
    state = random.getstate()
    first = check(325741)
    second = check(918353)
    assert all(a != b for a, b in zip(first, second))
    assert random.getstate() == state
