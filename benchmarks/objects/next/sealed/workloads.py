"""Five deterministic synthetic exports of mutable flat records."""

from random import Random


def _pick(rng, seq):
    return seq[int(rng.random() * len(seq))]


def _sample(rng, choices, n):
    pool = list(choices)
    out = []
    for _ in range(n):
        out.append(pool.pop(int(rng.random() * len(pool))))
    return out


def _optional(record, name, value, include):
    if include:
        record[name] = value
    else:
        record.pop(name, None)


def _snapshot(record, first=()):
    """Move any present priority fields to the front, preserving other order."""
    snap = {key: record[key] for key in first if key in record}
    snap.update(record)
    return snap


def _cold_chain(rng):
    row = {"unit": f"CX-{_pick(rng, range(100, 1000))}", "at": 0, "mode": "auto",
           "target-mc": 3200, "probe-mc": None, "return-mc": None,
           "compressor": False, "door-open": False, "alarm": None}
    samples = []
    temp = 3000 + _pick(rng, range(400))
    door = 0
    for tick in range(416):
        if not door and rng.random() < 0.045:
            door = _pick(rng, (1, 2, 3, 4))
        if temp > 3500 or temp < 3000:
            row["compressor"] = temp > 3500
        temp += (380 if door else 43) - 128 * row["compressor"] + _pick(rng, range(-28, 29))
        missing = rng.random() < 0.04
        alarm = "probe lost" if missing else "door open" if door else None
        row["at"] = 1_750_000_000 + tick * 45
        row["probe-mc"] = None if missing else temp
        row["return-mc"] = temp + _pick(rng, range(70, 450))
        row["door-open"] = bool(door)
        row["alarm"] = alarm
        row["mode"] = "inspect" if missing else "load" if door else "auto"
        _optional(row, "dock", "Bay " + _pick(rng, "ABCD"), door)
        _optional(row, "battery-pct", 99 - tick // 12, tick % 8 == 0)
        _optional(row, "retry", 45, missing)
        samples.append(_snapshot(row, ("alarm", "at") if alarm else ()))
        door = max(0, door - 1)
    return samples


# Source and translated text have the same placeholder and punctuation rules.
_COPY = (
    ("open", 'Open "{name}" in {path}?'),
    ("replace", 'An item named "{name}" exists.\nReplace {path}?'),
    ("saved", "Saved\t{name}\nLocation\t{path}"),
    ("missing", 'Could not find "{name}".\nCheck the folder {path}.'),
)
_TEXT = {
    "fr": ("Ouvrir « {name} » dans {path} ?",
           "« {name} » existe déjà.\nRemplacer {path} ?",
           "Enregistré\t{name}\nEmplacement\t{path}",
           "« {name} » est introuvable.\nVérifiez le dossier {path}."),
    "de": ("„{name}“ in {path} öffnen?",
           "„{name}“ ist bereits vorhanden.\n{path} ersetzen?",
           "Gespeichert\t{name}\nSpeicherort\t{path}",
           "„{name}“ wurde nicht gefunden.\nOrdner {path} prüfen."),
    "ja": ("{path} で「{name}」を開きますか？",
           "「{name}」は既に存在します。\n{path} を置き換えますか？",
           "保存済み\t{name}\n場所\t{path}",
           "「{name}」が見つかりません。\nフォルダー {path} を確認してください。"),
    "es": ("¿Abrir «{name}» en {path}?",
           "«{name}» ya existe.\n¿Reemplazar {path}?",
           "Guardado\t{name}\nUbicación\t{path}",
           "No se encontró «{name}».\nComprueba la carpeta {path}."),
}


def _locale_pack(rng):
    products = ("Canvas", "Slides", "Sound", "Notebook", "Capture")
    files = ("Café du matin", "風景", 'Story "B"', "Dawn 🌅", "Draft", "A & B")
    output = []
    for issue in range(80):
        action = _pick(rng, range(len(_COPY)))
        name = _pick(rng, files) + f" {issue + 1}"
        product = _pick(rng, products)
        path = f"R:\\{product}\\Staging\\{name}"
        label, source = _COPY[action]
        draft = {"app": product, "ticket": 83000 + issue, "action": label,
                 "source": source.format(name=name, path=path)}
        for locale in _sample(rng, _TEXT, len(_TEXT)):
            approved = rng.random() < 0.73
            missing = not approved and rng.random() < 0.35
            draft["locale"] = locale
            draft["translation"] = (None if missing else
                                    _TEXT[locale][action].format(name=name, path=path))
            draft["approved"] = approved
            _optional(draft, "review", "New copy" if missing else "Check line breaks", not approved)
            _optional(draft, "shortcut", _pick(rng, ("Ctrl+S", "⌘S")), label == "saved")
            first = ("locale", "translation") if approved else ("review", "ticket")
            output.append(_snapshot(draft, first))
    return output


def _bike_docks(rng):
    streets = ("elm", "hill", "river", "west", "pine", "king", "fern", "harbour", "north")
    sites = ("gate", "lane", "park", "oval", "quay", "market", "square", "loop")
    keys = [f"{road}-{site}" for road in streets for site in sites]
    board = {"minute": 0, "dispatch": False, "zone": "central"}
    counts = {station: _pick(rng, range(21)) for station in keys}
    board.update(counts)
    snapshots = []
    for tick in range(256):
        board["minute"] = 420 + tick
        board["dispatch"] = tick % 20 < 3
        for station in _sample(rng, keys, _pick(rng, (2, 3, 5, 8))):
            counts[station] = min(20, max(0, counts[station] + _pick(rng, (-2, -1, 1, 2))))
            event = rng.random()
            if event < 0.04:
                board.pop(station, None)  # omitted during service, then appended on return
            elif event < 0.10:
                board[station] = None
            elif event < 0.15:
                board[station] = "closed"
            else:
                board[station] = counts[station]
        _optional(board, "truck", _pick(rng, ("East", "North", "Central")), board["dispatch"])
        snapshots.append(_snapshot(board, ("truck", "dispatch") if board["dispatch"] else ()))
    return snapshots


def _ledger(rng):
    items = (("poster", 1900), ("ticket", 2600), ("guide", 750), ("badge", 275),
             ("pass", 6900), ("print", 14250), ("voucher", 10000))
    journal = []
    site = _pick(rng, range(20, 60))
    base = 8_200_000_000_000_000_000 + site * 1_000_000
    for index in range(320):
        group = _pick(rng, ("sale", "sale", "sale", "refund", "pending", "void"))
        item, price = _pick(rng, items)
        units = _pick(rng, (1, 2, 3, 5, 10))
        discount = _pick(rng, (0, 0, 0, 5, 15))
        gross = units * price
        total = gross - gross * discount // 100
        if group == "refund":
            total = -total
        record = {"entry": base + index, "site": site, "batch": 25 + index // 32,
                  "kind": group, "sku": item, "quantity": units,
                  "unit-cents": price, "discount-pct": discount,
                  "net-cents": None if group == "pending" else 0 if group == "void" else total,
                  "posted": group in ("sale", "refund"), "currency": "AUD"}
        if discount:
            record["campaign"] = "Opening week" if discount == 5 else "Members"
        if group in ("refund", "void"):
            record["source-entry"] = base - 500 + index
            record["reason"] = _pick(rng, ("duplicate", "returned", "rebooked"))
        if record["posted"]:
            record["sequence"] = index + 1
        journal.append(_snapshot(record, ("kind", "reason", "source-entry")
                                 if not record["posted"] or group == "refund" else ()))
    return journal


def _publication(rng):
    cities = ("Tern Bay", "Oak Crossing", "Port Indigo", "Gull Island", "White Cliffs",
              "Cedar Hill", "Pebble Cove", "Morgan Quay")
    venues = ("station hall", "waterfront", "public library", "clock tower", "art museum",
              "flower market", "old ferry", "summer theatre", "boat sheds", "east gate",
              "botanical garden", "tram depot")
    subjects = ("hand-painted signs", "small murals", "old maps", "wooden models",
                "harbour photographs", "the original blue tiles", "silk prints",
                "the history of the rail link", "postcards from the archive")
    actions = ("Compare the street plan with the map in the entrance.",
               "The volunteers have copies of the walking guide.",
               "There is an illustrated timeline in the waiting area.",
               "A short detour leads to a courtyard with benches.",
               "Pick up a programme for the weekend exhibitions.",
               "From here the trail follows the water for two blocks.",
               "Listen for a recording of the original station bell.",
               "The display changes each month during the summer.")
    pages = []
    for issue in range(140):
        city = _pick(rng, cities)
        route = _sample(rng, venues, _pick(rng, range(4, 13)))
        topics = _sample(rng, subjects, min(len(route), len(subjects)))
        stops = []
        for i, venue in enumerate(route):
            intro = "Start" if not i else "Finish" if i + 1 == len(route) else "Pause"
            if i + 1 < len(route):
                direction = _pick(rng, (f"The next stop is the {route[i+1]}.",
                                        "Continue along the signed route."))
            else:
                direction = "Return to the square for the bus."
            subject = topics[i % len(topics)]
            stops.append(f"{intro} at the {venue} for a closer look at {subject}. "
                         f"{_pick(rng, actions)} {direction}")
        edition = _pick(rng, ("web", "print", "bulletin"))
        body = (" " if edition == "web" else "\n\n").join(stops)
        page = {"number": issue + 1, "title": f"A walk through {city}",
                "edition": edition, "stops": len(route), "featured": len(route) >= 10,
                "summary": stops[0], "body": body, "credit": _pick(rng, (None, "Arts desk", "Local team"))}
        if edition == "print":
            page["caption"] = f'From the "{city}" collection'
        if edition == "bulletin":
            page["banner"] = "New route 🗺️"
        pages.append(_snapshot(page, ("title", "body") if page["featured"] else ()))
    return pages


def cases(seed: int) -> dict[str, list[dict]]:
    """Return independent ordered streams using private deterministic generators."""
    if type(seed) is not int:
        raise TypeError("seed must be a plain integer")
    return {
        "cold-chain": _cold_chain(Random(seed * 11 + 1)),
        "locale-pack": _locale_pack(Random(seed * 11 + 2)),
        "bike-docks": _bike_docks(Random(seed * 11 + 3)),
        "ledger": _ledger(Random(seed * 11 + 4)),
        "publication": _publication(Random(seed * 11 + 5)),
    }
