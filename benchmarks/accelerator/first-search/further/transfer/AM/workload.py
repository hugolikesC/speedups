"""Index pages for an imaginary atlas, with Cyrillic and Latin names side by side.

A lookup list mixes full names with a few searches by stem. About a third of
the names belong to other sheets and are withheld from this edition. The two
sets use the same spelling rules so even absent names can look familiar.
"""

from random import Random


_ROOTS = (
    ("Вел", "Vel"), ("Зор", "Zor"), ("Лем", "Lem"), ("Тар", "Tar"),
    ("Нор", "Nor"), ("Дув", "Duv"), ("Рен", "Ren"), ("Сил", "Sil"),
    ("Бал", "Bal"), ("Гов", "Gov"), ("Фир", "Fir"), ("Кес", "Kes"),
    ("Пел", "Pel"), ("Мал", "Mal"), ("Тив", "Tiv"), ("Вес", "Ves"),
    ("Кур", "Kur"), ("Сав", "Sav"), ("Мер", "Mer"), ("Дан", "Dan"),
    ("Рун", "Run"), ("Вир", "Vir"), ("Зел", "Zel"), ("Лад", "Lad"),
    ("Бур", "Bur"), ("Лин", "Lin"), ("Мор", "Mor"), ("Нев", "Nev"),
    ("Тес", "Tes"), ("Вал", "Val"), ("Гур", "Gur"), ("Пол", "Pol"),
    ("Ред", "Red"), ("Зав", "Zav"), ("Дел", "Del"), ("Кан", "Kan"),
    ("Сол", "Sol"), ("Лут", "Lut"), ("Пир", "Pir"), ("Бес", "Bes"),
)
_VOWELS = (("а", "a"), ("е", "e"), ("и", "i"), ("о", "o"), ("у", "u"))
_ENDINGS = (
    ("бор", "bor"), ("вец", "vets"), ("град", "grad"), ("дол", "dol"),
    ("лог", "log"), ("мир", "mir"), ("нка", "nka"), ("тин", "tin"),
    ("ск", "sk"), ("вка", "vka"), ("лес", "les"), ("ров", "rov"),
    ("нск", "nsk"), ("мыс", "mys"), ("дар", "dar"), ("рье", "rye"),
    ("вод", "vod"), ("поль", "pol"), ("нин", "nin"), ("лка", "lka"),
    ("рск", "rsk"), ("нцы", "ntsy"), ("ток", "tok"), ("щина", "shchina"),
)
_FEATURES = ("река", "посёлок", "озеро", "хребет", "город", "остров", "бухта")


def generate(seed, count, length, terms):
    rng = Random(seed)
    # Fixed-width roots and prefix-free endings keep full names distinct
    # even for a substring search in either script.
    names = [(a + b + c, x + y + z) for a, x in _ROOTS
             for b, y in _VOWELS for c, z in _ENDINGS]
    rng.shuffle(names)
    # Keep some names outside the edition even if the pages span multiple
    # passes through the catalog. Only the encoded entries are reshuffled.
    reserve = (terms + 2) // 3
    entries = [f"{native}\t{latin}\t{rng.choice(_FEATURES)}\t".encode()
               for native, latin in names[:-reserve]]
    cells = [f"{col}{row}\n".encode() for col in "ABCDEFGH" for row in range(1, 13)]
    first = rng.randrange(1000, 9000)
    files = []
    pos = written = 0
    for page in range(count):
        header = f"Лист {first + page} / Sheet index\n".encode()[:length]
        room = length - len(header)
        lines = []
        for _ in range(len(entries)):
            line = entries[pos] + rng.choice(cells)
            if len(line) > room:
                break
            lines.append(line)
            room -= len(line)
            pos += 1
            if pos == len(entries):
                rng.shuffle(entries)
                pos = 0
        files.append((header + b"".join(sorted(lines))).ljust(length))
        written += len(lines)

    # Sample across the pages that fit, including a few short prefixes.
    covered = min(written, len(entries))
    hits = min(terms - reserve, covered)
    chosen = rng.sample(names[:covered], hits) + names[covered:covered + terms - hits]
    words = []
    for i, pair in enumerate(chosen):
        name = pair[i % 2]
        if i < hits and i % 9 == 0:
            name = name[:4]
        words.append(name.encode())
    rng.shuffle(words)
    return tuple(files), tuple(words)
