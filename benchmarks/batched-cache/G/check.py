"""Check the retail workloads directly, including exact result types."""

from decimal import Decimal, ROUND_HALF_UP
import json
import random
from xml.etree.ElementTree import Element, SubElement, tostring

from cases import _inputs, _receipt_renderer, _replenishment, cases


def expected_row(offer):
    # Use decimal dollars and a markup writer, independently of the renderer.
    title, grams, price, discount = offer
    cent = Decimal("0.01")
    dollars = Decimal(price) * (100 - discount) / 10000
    paid = dollars.quantize(cent, rounding=ROUND_HALF_UP)
    unit = (paid * 100 / grams).quantize(cent, rounding=ROUND_HALF_UP)
    row = Element("tr")
    for text in (f"{title} ({grams} g)", "$" + str(paid), "$" + str(unit) + " / 100 g"):
        SubElement(row, "td").text = text
    return tostring(row, encoding="unicode")


def expected_cases(raw):
    if raw is None:
        return None
    item = json.loads(raw)
    stock = item["inbound"] - item["allocated"] + sum(item["bins"])
    if stock >= item["minimum"]:
        return 0
    assert item["pack"] > 0
    packs = 0
    while stock < item["target"]:
        stock += item["pack"]
        packs += 1
    return packs


def boundaries():
    # Both price calculations land on half cents, including the second
    # calculation after rounding the discounted price to 94 cents.
    render = _receipt_renderer({"bag": ("A & B", 400, 110, 15)})
    assert render("bag") == (
        "<tr><td>A &amp; B (400 g)</td><td>$0.94</td><td>$0.24 / 100 g</td></tr>"
    )
    assert render("absent") is None

    item = {"bins": [3, 5], "inbound": 2, "minimum": 6, "target": 17, "pack": 6}
    codes = {"at-min": 4, "whole": 5, "partial": 6, "backlog": 12}
    records = {s: json.dumps(dict(item, allocated=n)) for s, n in codes.items()}
    order = _replenishment(records)
    assert [order(s) for s in codes] == [0, 2, 3, 4]
    assert order("absent") is None


def validate(stream, replay, records, source_batches, reference):
    assert type(stream) is tuple and len(stream) == 3
    name, evaluate, batches = stream
    second_name, again, rebuilt = replay
    assert second_name == name and batches == rebuilt == source_batches
    assert batches is not rebuilt and all(a is not b for a, b in zip(batches, rebuilt))
    assert type(batches) is list and 5 <= len(batches) <= 100
    assert all(type(group) is list for group in batches)
    assert len({id(group) for group in batches}) == len(batches)
    ids = [code for group in batches for code in group]
    assert 300 <= len(ids) <= 4500 and all(type(code) is str for code in ids)
    assert len({id(code) for code in ids}) == len(ids)
    assert all(a is not b for g, h in zip(batches, rebuilt) for a, b in zip(g, h))

    results = [evaluate(code) for code in ids]
    for code, value in zip(ids, results):
        expected = reference(records.get(code))
        assert type(value) is type(expected) and value == expected, (name, code)
    assert evaluate("unlisted") is None
    reverse = [again(code) for group in reversed(rebuilt) for code in reversed(group)]
    assert reverse == results[::-1]
    assert results == [evaluate(code) for code in ids]
    assert batches == rebuilt == source_batches

    within = sum(len(group) - len(set(group)) for group in batches)
    if name == "g-receipts":
        assert len(batches) == 60 and len(records) == 144 and within > 0
        assert any("Bay &amp; Field" in row for row in results)
    else:
        assert [len(b) for b in batches] == [30] * 31 + [15]
        assert len(set(ids[:900])) == 900 and len(set(ids[900:])) == 45
        assert set(ids[900:]) <= set(ids[:900])
        assert results[:900].count(None) == 18 and within == 0
        assert 0 in results and any(v is not None and v > 0 for v in results)
    print(f"{name}   {len(batches)} batches   {len(ids)} requests   "
          f"{len(set(ids))} distinct IDs   {within} within-batch repeats")


def check(seed):
    state = random.getstate()
    streams = list(cases(seed))
    replay = list(cases(seed))
    assert [stream[0] for stream in streams] == ["g-receipts", "g-restock"]
    assert len(replay) == 2
    offers, inventory = _inputs(seed)
    print("seed", seed)
    validate(streams[0], replay[0], *offers, expected_row)
    validate(streams[1], replay[1], *inventory, expected_cases)
    assert random.getstate() == state


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks.")
    boundaries()
    for seed in (131047, 700823):
        check(seed)
