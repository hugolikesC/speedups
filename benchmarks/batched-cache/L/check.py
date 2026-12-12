"""Check the two application streams without a cache or a timing harness."""
from xml.etree.ElementTree import fromstring

from cases import cases, end_column, visit_label


def check_label(request, result):
    lang, minutes, room = request.split("|", 2)
    assert type(result) is str and lang in ("en", "fr")
    node = fromstring(result)
    assert node.tag == "p" and node.attrib == {"lang": lang}
    title, br = node
    assert title.tag == "b" and title.text == room and len(title) == 0
    assert br.tag == "br" and not br.text
    note = br.tail
    if int(minutes) == 0:
        assert note == {"en": "Drop in at any time.", "fr": "Venez à tout moment."}[lang]
        return

    # Decode the phrase back into minutes. Reject incorrect plurals, duplicate
    # units, out-of-order units and unconverted hours.
    introduction, conjunction, hour = {
        "en": ("Allow ", " and ", "hour"),
        "fr": ("Prévoyez ", " et ", "heure"),
    }[lang]
    assert note.startswith(introduction) and note.endswith(".")
    previous = 61
    total = 0
    for part in note[len(introduction):-1].split(conjunction):
        digits, unit = part.split()
        number = int(digits)
        base = unit.removesuffix("s")
        scale = {hour: 60, "minute": 1}[base]
        assert 0 < number and scale < previous
        assert scale == 60 or number < 60
        assert unit.endswith("s") == (number != 1)
        total += scale * number
        previous = scale
    assert total == int(minutes)


def check_column(line, result):
    assert type(result) is int and line.isascii()
    cursor = end = 0
    for char in line:
        if char == "\t":
            cursor = 8 * (cursor // 8 + 1)
        else:
            cursor += 1
            if char != " ":
                end = cursor
    assert result == end


def check_seed(seed):
    streams = list(cases(seed))
    assert streams == list(cases(seed))
    assert [s[0] for s in streams] == ["l-visit-labels", "l-index-ruler"]
    for stream, oracle in zip(streams, (check_label, check_column)):
        assert type(stream) is tuple
        name, evaluate, batches = stream
        assert type(batches) is list and 5 <= len(batches) <= 100
        count = sum(map(len, batches))
        assert 300 <= count <= 4500
        seen = {}
        repeats_inside = False
        repeats_across = False
        for batch in batches:
            assert type(batch) is list and all(type(x) is str for x in batch)
            repeats_inside |= len(set(batch)) < len(batch)
            repeats_across |= any(x in seen for x in batch)
            for request in batch:
                answer = evaluate(request)
                oracle(request, answer)
                assert seen.setdefault(request, answer) == answer
        assert repeats_across and repeats_inside == (oracle is check_label)
        for request, expected in reversed(seen.items()):
            assert evaluate(request) == expected
        print(seed, name, len(batches), "batches,", count, "requests,", len(seen), "distinct")


def check():
    for lang in ("en", "fr"):
        for minutes in (0, 1, 2, 59, 60, 61, 120, 121, 159, 999):
            label = f"{lang}|{minutes}|Art & Ink <Annex>"
            check_label(label, visit_label(label))
    for invalid in ("", "xx|90|Hall", "fr|-1|Salle", "en|5|", "fr|?"):
        assert visit_label(invalid) is None
    for line in ("", "  \t", "\tx", "12345678\tx", "x  \t y \t  ", "a\t\tb "):
        check_column(line, end_column(line))
    for seed in (131047, 700823):
        check_seed(seed)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run the checks with assertions enabled")
    check()
