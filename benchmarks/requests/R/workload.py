"""Two synthetic quality-control desks with conditional diagnostic queries."""
from random import Random


_HOMES = 48
_MEMBERS = 80
_CONTACT_INPUT = 4 * _HOMES
_CONTACT_QUERY = 6 * _HOMES
_PAGE = 48


def _clean(value):
    return " ".join((value or "").split()) or None


def _directory(q, read, ask):
    # All household questions come before the members who can share them.
    if q < _CONTACT_QUERY:
        home, field = divmod(q, 6)
        base = home * 6
        if field < 4:
            return _clean(read(home * 4 + field))
        if field == 4:  # Only check the next component if the previous one passed.
            if not ask(base):
                return "missing street"
            if not ask(base + 2):
                return "missing town"
            code = ask(base + 3) or ""
            if not (len(code) == 5 and code.isascii() and code.isdigit()):
                return "bad postal code"
            return None
        if ask(base + 4):
            return None
        line = ", ".join(filter(None, (ask(base), ask(base + 1))))
        return f"{line}, {ask(base + 2)} {ask(base + 3)}"

    member, field = divmod(q - _CONTACT_QUERY, 7)
    src = _CONTACT_INPUT + member * 4
    base = _CONTACT_QUERY + member * 7
    if field == 0:
        return _clean(read(src + 1))
    if field == 1:
        return (_clean(read(src + 2)) or "auto").lower()
    if field == 2:
        local, at, host = (read(src + 3) or "").strip().partition("@")
        return local + at + host.lower() or None
    if field == 3:
        email = ask(base + 2)
        if not email:
            return "missing email"
        user, _, host = email.partition("@")
        if not user or "@" in host or "." not in host or any(c.isspace() for c in email):
            return "bad email"
        return None
    if field == 4:  # Automatic delivery prefers a usable inbox.
        pref = ask(base + 1)
        if pref == "auto":
            return "post" if ask(base + 3) else "email"
        return pref
    if field == 5:
        route = ask(base + 4)
        if route == "hold":
            return "on hold"
        if route not in ("email", "post"):
            return "unknown preference"
        if not ask(base):
            return "missing name"
        return ask(base + 3) if route == "email" else ask(6 * read(src) + 4)
    if ask(base + 5):
        return None
    if ask(base + 4) == "email":
        return f"{ask(base)} <{ask(base + 2)}>"
    return f"{ask(base)}\n{ask(6 * read(src) + 5)}"


def _address(rng):
    street = f" {rng.randrange(1, 400)}   Cedar Walk "
    return (street if rng.randrange(16) else None,
            rng.choice((None, None, "Unit 1", "Unit  2")),
            rng.choice((" Hilltown ", "Bay View", "Eastford", "North Vale", None)),
            f"{rng.randrange(100000):05d}" if rng.randrange(10) else "123")


def _member(rng, i):
    mail = f"  Member{i}@EXAMPLE.INVALID "
    name = rng.choice((f" Member {i} ", f"Member  {i}")) if rng.randrange(20) else None
    pref = rng.choice((None, "Auto", " post ", "Post", "EMAIL", "hold"))
    return (i % _HOMES, name, pref if rng.randrange(20) else "other",
            rng.choice((mail, mail, mail, mail.strip().replace("EXAMPLE", "example"),
                        None, "missing-host@")))


def _directory_sample(rng):
    initial = tuple(v for _ in range(_HOMES) for v in _address(rng))
    initial += tuple(v for i in range(_MEMBERS) for v in _member(rng, i))
    frames = []
    for tick in range(120):
        start = (tick // 4 * 16) % _MEMBERS
        focus = start + rng.randrange(16)
        edits = {}
        if tick and tick % 9:
            if tick % 5 == 0:
                h, col = rng.randrange(_HOMES), rng.randrange(4)
                edits[4 * h + col] = _address(rng)[col]
            else:
                col = rng.choice((0, 1, 2, 2, 3, 3))
                value = _member(rng, focus)[col] if col else rng.randrange(_HOMES)
                edits[_CONTACT_INPUT + 4 * focus + col] = value
        requests = []
        if tick % 23 != 22:  # Some saves run without a visible page.
            if tick % 4 == 0:
                requests.extend(_CONTACT_QUERY + i * 7 + 5 for i in range(_MEMBERS))
            for i in range(start, start + 16):
                base = _CONTACT_QUERY + i * 7
                requests.extend((base + 4, base + 5, base + 6))
            requests.append(_CONTACT_QUERY + focus * 7 + 3)
        frames.append((edits, tuple(requests)))
    return initial, _CONTACT_QUERY + 7 * _MEMBERS, _directory, frames


def _cents(text):
    amount = (text or "").strip()
    if not amount:
        return None
    whole, _, fraction = amount.partition(".")
    digits = whole + fraction
    if not (1 <= len(whole) <= 6 and len(fraction) == 2 and
            digits.isascii() and digits.isdigit()):
        return -1
    return int(digits)


def _listing(q, read, ask):
    # Six normalized fields, then checks, an effective price and a card.
    row, field = divmod(q, 12)
    src, base = 8 * row, 12 * row
    if field in (0, 2):
        return (_clean(read(src + field)) or "").upper() or None
    if field == 1:
        return _clean(read(src + 1))
    if field in (3, 4):
        return _cents(read(src + field))
    if field == 5:
        return _clean(read(src + 7))
    if field == 6:
        sku = ask(base) or ""
        if not (len(sku) == 8 and sku.startswith("P-") and sku[2:].isascii()
                and sku[2:].isdigit()):
            return "bad stock code"
        return None if ask(base + 1) else "missing title"
    if field == 7:
        price = ask(base + 3)
        if not price or price < 0:
            return "bad price"
        offer = ask(base + 4)
        return None if offer is None or 0 < offer < price else "bad offer"
    if field == 8:
        if ask(base + 7):
            return None
        return ask(base + 4) or ask(base + 3)
    if field == 9:
        mode = ask(base + 2)
        if mode == "DOWNLOAD":
            return None if ask(base + 5) else "missing file"
        if mode not in ("PARCEL", "PICKUP"):
            return "unknown delivery"
        stock = read(src + 5)
        if stock is None or stock < 0:
            return "bad stock"
        if mode == "PARCEL" and stock and (read(src + 6) or 0) <= 0:
            return "missing weight"
        return None
    if field == 10:
        return ask(base + 6) or ask(base + 7) or ask(base + 9)
    if ask(base + 10):
        return None
    units = "digital" if ask(base + 2) == "DOWNLOAD" else str(read(src + 5))
    return f"{ask(base)} | {ask(base + 1)} | {ask(base + 8)}c | {units}"


def _money(n):
    return f" {n // 100}.{n % 100:02d} "


def _record(rng, serial):
    code = f" p-{serial:06d} " if rng.randrange(20) else "P-?"
    theme = rng.choice(("Coastal", "Woodland", "Alpine", "City"))
    title = f"{theme}  print {rng.randrange(1000)}" if rng.randrange(16) else None
    mode = rng.choice(("download", " parcel ", "parcel", "pickup", "DOWNLOAD", " PICKUP "))
    if not rng.randrange(24):
        mode = "unknown"
    price = rng.randrange(100, 50000)
    listed = _money(price) if rng.randrange(18) else "check"
    offer = rng.choice((None, None, None, _money(price // 2), _money(price * 3 // 4),
                        "0.00", ""))
    delivery = mode.strip().upper()
    if delivery == "DOWNLOAD":
        asset = f"art-{serial}" if rng.randrange(8) else None
        return code, title, mode, listed, offer, None, None, asset
    stock = rng.randrange(1, 200) if rng.randrange(4) else rng.choice((0, -1, None))
    grams = rng.randrange(10, 900) if delivery == "PARCEL" and rng.randrange(5) else None
    return code, title, mode, listed, offer, stock, grams, None


def _import_sample(rng):
    frames = []
    for page in range(96):
        current = tuple(v for i in range(_PAGE) for v in _record(rng, page * _PAGE + i + 1))
        if page == 0:
            initial = current
            edits = {}
        else:
            edits = {i: v for i, v in enumerate(current) if previous[i] != v}
        previous = current
        requests = [12 * i + 10 for i in range(_PAGE)]
        first = rng.randrange(_PAGE)
        for offset in range(rng.randrange(12, 25)):
            base = 12 * ((first + offset) % _PAGE)
            requests.extend((base + 11, base + 8, base + 9))
        frames.append((edits, tuple(requests)))
    return initial, 12 * _PAGE, _listing, frames


def cases(seed: int):
    rng = Random(seed)
    return {"member-delivery-checks": _directory_sample(rng),
            "listing-import-checks": _import_sample(rng)}
