"""Synthetic indoor football fixtures, live scores and calendar updates."""
from random import Random


def _draw(seed):
    random = Random(seed).random

    def below(n):
        # Use only the stable 53-bit random() sequence, rejecting a partial bin.
        limit = (1 << 53) - (1 << 53) % n
        while True:
            x = int(random() * (1 << 53))
            if x < limit:
                return x % n

    return below


def _shuffle(items, draw):
    for k in range(len(items), 1, -1):
        j = draw(k)
        items[k - 1], items[j] = items[j], items[k - 1]


def _pairings(draw):
    # Fictional team display names. One accent uses a combining code point.
    ring = ["Brume bleue", "Comètes 🪐", "Mica vert", "Soleil d’or",
            "Be\u0301ryl", "Vents du Nord", 'Éclats "B"', "琥珀",
            "Fougères", "Luciole 7", "Galets orange", "Zéphyrs"]
    _shuffle(ring, draw)
    for day in range(11):
        games = []
        for j in range(6):
            a, b = ring[j], ring[-1 - j]
            # The fixed team alternates. Every rotating team visits each slot.
            if (day if j == 0 else j) % 2:
                a, b = b, a
            games.append((a, b))
        _shuffle(games, draw)
        yield games
        ring[1:] = ring[-1:] + ring[1:-1]


def _identifier(offset):
    # The feed sends an unsigned serial through a signed 64-bit field.
    serial = (1 << 63) - 33 + offset
    return serial if serial < (1 << 63) else serial - (1 << 64)


def _score(phase, home=None, away=None):
    return {"état": phase, "en_direct": phase == "mi-temps",
            "buts_dom": home, "buts_ext": away}


def _half(draw):
    return sum(draw(5) == 0 for _ in range(6))


def cases(seed: int) -> dict[str, list[dict]]:
    """Return complete cards, always as fresh dictionaries in publication order."""
    draw = _draw(seed)
    records = []
    times = ("09:00", "10:00", "11:00", "12:00")
    for day, games in enumerate(_pairings(draw)):
        fixtures = []
        featured = draw(6)
        for slot, (home, away) in enumerate(games):
            game = {"id_match": _identifier(day * 6 + slot), "journée": day + 1,
                    "heure": times[slot // 2], "terrain": 1 + slot % 2,
                    "domicile": home, "extérieur": away}
            if slot == featured:
                game["chaîne"] = 'Flux "A"' if day % 2 == 0 else 'Flux "B"'
            fixtures.append(game)
            records.append(game | _score("prévu"))

        # Move one game into the reserve window on its original court.
        moved = fixtures[draw(6)]
        old = moved["heure"]
        moved["heure"] = times[-1]
        notice = moved | _score("prévu")
        notice["ancienne_heure"] = old
        notice["motif"] = "Accord des équipes\nCréneau de réserve"
        records.append(notice)

        for time in times:
            playing = []
            for game in fixtures:
                if game["heure"] == time:
                    h, a = _half(draw), _half(draw)
                    playing.append((game, h, a))
                    records.append(_score("mi-temps", h, a) | game)
            for game, h, a in playing:
                h += _half(draw)
                a += _half(draw)
                score = _score("terminé", h, a)
                score["vainqueur"] = None if h == a else game["domicile" if h > a else "extérieur"]
                records.append(score | game)
                if time == times[-1]:
                    # The calendar republishes the same final, fixture fields first.
                    records.append(game | score)
    return {"futsal-match-feed": records}
