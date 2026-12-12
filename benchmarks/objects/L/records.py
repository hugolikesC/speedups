"""Synthetic multilingual cue sheets for a walking-tour subtitle editor."""

from random import Random


_STOPS = (
    ("Café des Nuages", "☕"), ("Cafe\u0301 du Jardin", "🌿"),
    ('Galerie “Écho”', "🖼️"), ("アトリエの庭", "🧑🏽‍🎨"),
    ("باب الورد", "🌹"), ("Café de la Pluie", "☂️"),
    ("Cafe\u0301 des Rêves", "🌙"), ("Pátio do Sol", "☀️"),
    ("나무 정원", "🌳"), ("Rivière & Jardin", "🗺️"),
    ("Cour des Lanternes", "🏮"), ("窓辺の工房", "🪟"),
)

# Four cues at each stop. Retain the line endings of the imported tracks.
_SCRIPT = (
    ('Stop {n}, "{place}".\nListen for the bell.',
     'Arrêt {n}, « {place} ».\r\nÉcoutez la cloche.',
     '{n}番「{place}」\n鐘の音を聞いてください。',
     'المحطة \u2068{n}\u2069 «\u2068{place}\u2069»\nاستمع إلى صوت الجرس.'),
    ('Find the sign marked "{icon}".\nThe path starts here.',
     'Repérez le panneau « {icon} ».\r\nLe sentier commence ici.',
     '「{icon}」の標識を探してください。\nここが出発点です。',
     'ابحث عن علامة «{icon}».\nيبدأ المسار هنا.'),
    ('Choose track "{track}".\nPress "Play" once.',
     'Choisissez la piste « {track} ».\r\nAppuyez une fois sur « Lecture ».',
     '「{track}」を選んで、\n「再生」を一度押してください。',
     'اختر المقطع «\u2068{track}\u2069».\nاضغط على «تشغيل» مرة واحدة.'),
    ('Before leaving "{place}",\nreturn to the map.',
     'Avant de quitter « {place} »,\r\nrevenez à la carte du guide.',
     '「{place}」を出る前に、\n地図に戻ってください。',
     'قبل مغادرة «\u2068{place}\u2069»،\nارجع إلى الخريطة.'),
)

_COLUMNS = ("In (ms)", "Out (ms)", 'English "voice"', "Français", "日本語\n字幕",
            "العَرَبِيَّة", "Vérifié", "Notes\\repères")


def _book(rng):
    cues = []
    start = 0
    for number, (place, icon) in enumerate(_STOPS, 1):
        track = f"{number:02d}-{rng.choice('ABC')}"
        for part, lines in enumerate(_SCRIPT):
            end = start + rng.randint(3200, 5600)
            texts = [s.format(n=number, place=place, icon=icon, track=track) for s in lines]
            # Raw page and field separators from a pasted transcript.
            note = f'Page {number}\f{place}\x1f{track}\u2028{icon}' if part == 0 else None
            cues.append([start, end, *texts, False, note])
            start = end + rng.randint(300, 600)
    return cues


def _screen(rows, first, focus, by_track=False, notes=False, playing=False):
    record = {
        'Titre "guide"': "Promenade — 散歩 — جولة",
        "Dossier\\piste": f"Promenade\\Étapes\\{first // 4 + 1:02d}",
        "Position (ms)": rows[focus][1 if playing else 0],
        "Sélection": None if playing else first + focus + 1,
        "Lecture": playing,
    }
    # The spelling inspector treats these as two different search strings.
    for word in ("Café", "Cafe\u0301"):
        record[f'Chercher\t"{word}"'] = sum(
            text.count(word) for row in rows for text in row[2:6]
        )

    width = len(_COLUMNS) if notes else len(_COLUMNS) - 1
    if by_track:
        order = ((r, c) for c in range(width) for r in range(len(rows)))
    else:
        order = ((r, c) for r in range(len(rows)) for c in range(width))
    for r, c in order:
        record[f"{first + r + 1:03d}\t{_COLUMNS[c]}"] = rows[r][c]
    return record


def cases(seed: int) -> dict[str, list[dict]]:
    rng = Random(seed)
    book = _book(rng)
    frames = []
    for first in range(0, len(book), 4):
        rows = book[first:first + 8]
        focus = rng.randrange(4)
        cue = rows[focus]
        column = rng.randrange(2, 6)

        def capture(by_track=True, notes=False, playing=False):
            frames.append(_screen(rows, first, focus, by_track, notes, playing))

        capture(False)
        capture()  # Compare tracks instead of grouping by cue.
        draft = cue[column]
        cue[column] = ""
        capture()
        cue[column] = " ".join(draft.splitlines())
        capture()
        capture(notes=True)
        cue[1] += rng.choice((-120, -80, 80, 120))
        cue[7] = f'QC\t{_COLUMNS[column]}\n"{cue[column]}"'
        capture(notes=True)
        cue[6] = True
        capture(notes=True)
        capture(False)
        capture(False, playing=True)
    return {"walking-tour-subtitles": frames}
