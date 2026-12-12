"""Check both editor views against the raw, unrendered records."""

from fractions import Fraction
from random import Random

if __package__:
    from . import cases
else:
    import cases


def picker(seed, batches):
    labels = {}
    for family, unit, variants in cases.PANTRY:
        for variant in variants:
            key = family + "/" + variant
            labels[key] = family + ", " + variant + " (" + unit + ")"
    order = sorted(labels, key=labels.get)
    rng = Random(seed)
    assert len(batches) == 60 * 3
    for i in range(0, len(batches), 3):
        target = rng.choice(order)
        family, variant = target.split("/")
        broad, group, narrow = batches[i:i + 3]
        assert broad == [k for k in order if k.startswith(family[0])][:10]
        assert group == [k for k in order if k.startswith(family + "/")]
        assert narrow == [k for k in group if k.startswith(family + "/" + variant[0])]
        assert target in narrow
    return labels


def cards(seed, batches):
    rows = cases._book(seed)
    titles, chapters, answers = {}, {}, {}
    saw_half = False
    for code, grain, title, base, parts in rows:
        assert code not in titles and base in (2, 3, 4, 6)
        assert len(parts) == 5 and parts[0][0] == "cooked " + grain
        titles[code] = title
        chapters.setdefault(grain, []).append(code)
        for size in (2, 4, 6):
            lines = [title + " | serves " + str(size)]
            for food, unit, amount in parts:
                assert amount > 0 and amount % 5 == 0 and unit in ("g", "mL")
                quantity = Fraction(amount * size, base)
                saw_half |= quantity.denominator == 2
                rounded = int(quantity + Fraction(1, 2))
                lines.append(" ".join((str(rounded), unit, food)))
            answers[code + "/" + str(size)] = "\n".join(lines)

    assert len(titles) == len(set(titles.values())) == 180 and saw_half
    groups = [sorted(chapters[g], key=titles.get) for g in sorted(chapters)]
    long_titles = [code for code in titles if len(titles[code]) > 44]
    assert 0 < len(long_titles) < len(titles)
    groups.append(sorted(long_titles, key=lambda k: (-len(titles[k]), titles[k])))
    assert batches == [[key + "/" + size for key in group]
                       for size in ("2", "4", "6") for group in groups]
    assert {k for page in batches for k in page} == answers.keys()
    return answers


def check(seed):
    streams = list(cases.cases(seed))
    again = list(cases.cases(seed))
    names = ["f-ingredient-picker", "f-recipe-cards"]
    assert [row[0] for row in streams] == [row[0] for row in again] == names
    for (name, evaluate, batches), (_, other, replay), oracle in zip(
            streams, again, (picker, cards), strict=True):
        assert type(batches) is list and batches == replay and batches is not replay
        assert all(type(page) is list and page for page in batches)
        assert len({id(page) for page in batches}) == len(batches)
        requests = [key for page in batches for key in page]
        assert 450 <= len(requests) <= 1800 and all(type(k) is str for k in requests)
        assert len({id(k) for k in requests}) == len(requests)
        expected = oracle(seed, batches)
        for key in requests:
            result = evaluate(key)
            assert type(result) is str and result == expected[key]
        assert all(other(key) == expected[key] for key in reversed(requests))
        assert evaluate("unknown") is None
        print(seed, name, len(batches), "batches", len(requests), "requests",
              len(set(requests)), "distinct IDs")
    return [pages for _, _, pages in streams]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    first = check(325741)
    second = check(918353)
    assert all(a != b for a, b in zip(first, second))
    print("PASS labels, scaled cards, order, types and reproducibility")
