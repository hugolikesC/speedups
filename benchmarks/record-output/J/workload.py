"""Synthetic cash journals and daily card settlements in integer cents."""
from itertools import count
from random import Random


SITES = ("Market", "Café", 'Hall "B"', "Atrium", "North & West", "Depot", "Gallery", "Pier 7")


def _snapshot(records, versions, render):
    # Use the entire immutable record as the key. Keep the version namespace
    # across this stream but publish only the currently referenced records.
    table, values = {}, {}
    for name, record in records.items():
        version = versions.setdefault(record, len(versions))
        table[name] = version
        if version not in values:
            values[version] = render(record)
    return table, values


def _post(book, number, source, destination, cents):
    for account, other, change in ((source, destination, -cents),
                                   (destination, source, cents)):
        opening, moves = book[account]
        book[account] = opening, moves + ((number, other, change),)


def _cash_row(record):
    opening, moves = record
    debit = sum(amount for _, _, amount in moves if amount > 0)
    credit = sum(-amount for _, _, amount in moves if amount < 0)
    return {
        "opening": opening,
        "debit": debit,
        "credit": credit,
        "balance": opening + debit - credit,
        "journal": [{"ref": ref, "peer": peer, "change": change}
                    for ref, peer, change in moves],
    }


def _cash(rng):
    book = {}
    for i, site in enumerate(SITES):
        book[site + " / safe"] = (500_000 + i * 10_000 + 100 * rng.randrange(20), ())
        for till in range(1, 9):
            book[f"{site} / till {till:02d}"] = (rng.choice((10_000, 15_000, 20_000)), ())

    frames, versions, refs = [], {}, count(1)
    for tick in range(28):
        if tick == 18:
            book = dict(reversed(tuple(book.items())))  # Export order changes.
        current = book.copy() if tick == 11 else book
        if tick in (11, 13):
            # A new till's proposed float is withdrawn at the next poll and
            # replaced with a smaller approved transfer one poll later.
            extra = SITES[2] + " / till pop-up"
            current[extra] = (0, ())
            _post(current, next(refs), SITES[2] + " / safe", extra,
                  15_000 if tick == 11 else 10_000)
        elif tick not in (0, 5, 12, 18, 25):
            for _ in range(rng.randint(1, 3)):
                site = rng.choice(SITES)
                safe = site + " / safe"
                till = rng.choice([k for k in current if k.startswith(site + " / till ")])
                cents = 500 * rng.randint(1, 10)
                opening, moves = current[till]
                available = opening + sum(x for _, _, x in moves)
                if rng.randrange(2) and available >= cents:
                    _post(current, next(refs), till, safe, cents)
                else:
                    _post(current, next(refs), safe, till, cents)
        frames.append(_snapshot(current, versions, _cash_row))
    return frames


def _settlement(store, gross, refunds):
    # Positive amounts are debits. The four entries sum to zero.
    rate = (165, 180, 195)[(store - 1) % 3]
    net = gross - refunds
    fee = (net * rate + 5000) // 10000
    prefix = f"outlet-{store:02d}/"
    return {prefix + "sales": -gross, prefix + "refunds": refunds,
            prefix + "fee": fee, prefix + "deposit": net - fee}


def _closes(rng):
    frames, versions = [], {}
    previous = {}
    for day in range(1, 21):
        today = {}
        for store in range(1, 49):
            gross = rng.randint(100_000, 1_800_000)
            refunds = rng.randint(1, gross // 12) if rng.randrange(5) else 0
            today.update(_settlement(store, gross, refunds))
        frames.append(_snapshot(today, versions, int))
        if day == 5:
            frames.append(_snapshot(today, versions, int))  # Sign-off refresh.
        if day == 12:
            # Compare with yesterday, return to today, then include one late refund.
            frames.append(_snapshot(previous, versions, int))
            frames.append(_snapshot(today, versions, int))
            today.update(_settlement(7, -today["outlet-07/sales"],
                                     today["outlet-07/refunds"] + 12_345))
            frames.append(_snapshot(today, versions, int))
        previous = today
    return frames


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    """Build two complete streams, each with a private version history."""
    rng = Random(seed)
    return {
        "j-cash-transfers": _cash(Random(rng.getrandbits(64))),
        "j-daily-close": _closes(Random(rng.getrandbits(64))),
    }
