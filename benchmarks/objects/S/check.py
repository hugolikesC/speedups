"""Untimed structural, schedule and exact UTF-8 checks."""
import json
import random
from collections import Counter
from itertools import combinations, product

from records import cases


_DETAILS = ("id_match", "journée", "heure", "terrain", "domicile", "extérieur")
_SCORES = ("état", "en_direct", "buts_dom", "buts_ext")
_TIMES = ("09:00", "10:00", "11:00", "12:00")


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def text(x):
    return type(x) is str and len(x) <= 4096 and not any(0xd800 <= ord(c) <= 0xdfff for c in x)


def valid(x):
    return (x is None or type(x) is bool or text(x)
            or (type(x) is int and -(1 << 63) <= x < (1 << 63)))


def wire(record):
    require(type(record) is dict and 1 <= len(record) <= 400, "record shape")
    require(all(text(k) and valid(v) for k, v in record.items()), "scalar type or bound")
    data = json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    encoded = data.encode("utf-8")
    decoded = json.loads(encoded, object_pairs_hook=list)
    require(decoded == list(record.items()) and all(type(record[k]) is type(v) for k, v in decoded),
            "ordered typed round trip")
    require(b"\n" not in encoded and encoded.endswith(b"}"), "wire delimiter")
    return encoded


def check_day(cards, day):
    planned, notice, updates, archive = cards[:6], cards[6], cards[7:-1], cards[-1]
    current = {r["id_match"]: r for r in planned}
    require(len(current) == 6 and sum("chaîne" in r for r in planned) == 1, "fixture count")
    require([(r["heure"], r["terrain"]) for r in planned] == list(product(_TIMES[:3], (1, 2))),
            "original schedule")
    for i, record in enumerate(planned + [notice]):
        details = _DETAILS + (("chaîne",) if "chaîne" in record else ())
        extra = ("ancienne_heure", "motif") if i == 6 else ()
        require(tuple(record) == details + _SCORES + extra, "calendar field order")
        require(record["état"] == "prévu" and record["en_direct"] is False and
                record["buts_dom"] is None and record["buts_ext"] is None, "premature score")

    shifted = notice["id_match"]
    old = current[shifted]
    require(notice["ancienne_heure"] == old["heure"] and "\n" in notice["motif"], "notice")
    current[shifted] = old | {"heure": _TIMES[-1]}
    require(tuple(notice.items())[:-2] == tuple(current[shifted].items()), "changed identity")
    timetable = [(r["heure"], r["terrain"]) for r in current.values()]
    require(len(set(timetable)) == 6, "court conflict")
    order = [(time, stage, court) for time in _TIMES for stage in ("mi-temps", "terminé")
             for court in (1, 2) if (time, court) in timetable]
    require([(r["heure"], r["état"], r["terrain"]) for r in updates] == order,
            "score updates out of order")

    halftime = {}
    for record in updates:
        original = current[record["id_match"]]
        details = _DETAILS + (("chaîne",) if "chaîne" in original else ())
        live = record["état"] == "mi-temps"
        scores = _SCORES if live else _SCORES + ("vainqueur",)
        require(tuple(record) == scores + details, "scoreboard field order")
        require(all(record[k] == original[k] for k in details), "fixture metadata drift")
        require(record["en_direct"] is live, "live flag")
        h, a = record["buts_dom"], record["buts_ext"]
        require(type(h) is int and type(a) is int, "score type")
        if live:
            require(0 <= h <= 6 and 0 <= a <= 6, "first half")
            halftime[record["id_match"]] = h, a
        else:
            x, y = halftime[record["id_match"]]
            require(0 <= h - x <= 6 and 0 <= a - y <= 6, "second half")
            winner = None if h == a else record["domicile"] if h > a else record["extérieur"]
            require(record["vainqueur"] == winner, "winner")
    last = updates[-1]
    require(archive == last and all(type(archive[k]) is type(v) for k, v in last.items())
            and archive["id_match"] == shifted and tuple(archive) == tuple(old) + ("vainqueur",)
            and wire(archive) != wire(last), "reordered final")
    require(all(type(r["id_match"]) is int and type(r["journée"]) is int and r["journée"] == day
                and type(r["terrain"]) is int for r in cards), "integer identifiers")
    return planned


def verify(records):
    require(type(records) is list and len(records) == 11 * 20, "stream length")
    require(len({id(r) for r in records}) == len(records), "mutable record reused")
    packets = tuple(map(wire, records))
    fields, size = sum(map(len, records)), sum(map(len, packets))
    require(1500 <= fields <= 40000 and size < 4 * 1024**2, "stream volume")
    clubs, hosts, pairs, ids = set(), Counter(), set(), []
    for day in range(11):
        games = check_day(records[20 * day:20 * day + 20], day + 1)
        names = [r[k] for r in games for k in ("domicile", "extérieur")]
        require(len(set(names)) == 12, "team appears twice in a round")
        clubs.update(names)
        hosts.update(r["domicile"] for r in games)
        pairs.update(tuple(sorted((r["domicile"], r["extérieur"]))) for r in games)
        ids.extend(r["id_match"] for r in games)
    require(len(clubs) == 12 and pairs == set(combinations(sorted(clubs), 2)), "pair coverage")
    require(sorted(hosts.values()) == [5] * 6 + [6] * 6, "home balance")
    require([i % (1 << 64) for i in ids] == list(range((1 << 63) - 33, (1 << 63) + 33)),
            "signed ID rollover")
    joined = b"".join(packets)
    for token in ('"journée"', "Be\u0301ryl", "🪐", "琥珀", '\\"B\\"', "\\n"):
        require(token.encode("utf-8") in joined, "UTF-8 or escape lost")
    return packets, (len(records), fields, len({tuple(r) for r in records}), size)


def main():
    before = random.getstate()
    saved = {}
    print("seed records fields layouts bytes")
    for seed in (1, 2):
        streams = cases(seed)
        require(type(streams) is dict and list(streams) == ["futsal-match-feed"], "case name")
        records = streams["futsal-match-feed"]
        packets, stats = verify(records)
        saved[seed] = records, packets
        print(seed, *stats)
    for seed, (records, packets) in saved.items():
        again = cases(seed)["futsal-match-feed"]
        require(tuple(map(wire, again)) == packets == tuple(map(wire, records)), "replay changed")
    require(saved[1][1] != saved[2][1] and before == random.getstate(), "seed isolation")


if __name__ == "__main__":
    main()
