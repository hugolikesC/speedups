"""Live shuttle sign and multilingual concourse service announcements."""

from functools import lru_cache
from json.encoder import encode_basestring_ascii as _quote
from random import Random


class _ShuttleSign:
    """Six single-line display strings from a safe alphabet, then an integer."""

    def __init__(self, names):
        labels = tuple(map(_quote, names))
        self.layout = (
            "[[" + labels[0] + ',"',
            *('"],[' + k + ',"' for k in labels[1:-1]),
            '"],[' + labels[-1] + ",",
        )

    def encode(self, values):
        bay, clock, departure, destination, line, notice, seconds = values
        a, b, c, d, e, f, g = self.layout
        return (f"{a}{bay}{b}{clock}{c}{departure}{d}{destination}"
                f"{e}{line}{f}{notice}{g}{seconds}]]\n").encode("ascii")


class _Concourse:
    """A live ASCII clock followed by recurring strings, integers and nulls."""

    def __init__(self, names):
        self.prefix = ("[[" + _quote(names[0]) + ',"').encode("ascii")
        keys = (_quote(k).replace("%", "%%") for k in names[1:])
        layout = '"],' + ",".join("[" + k + ",%s]" for k in keys) + "]\n"

        # Notice text can shift to another row as the carousel advances.
        @lru_cache(maxsize=64)
        def token(value):
            if value is None:
                return "null"
            return _quote(value) if type(value) is str else str(value)

        @lru_cache(maxsize=16)
        def page(fields):
            return (layout % tuple(map(token, fields))).encode("ascii")

        self.page = page

    def encode(self, values):
        return b"".join((self.prefix, values[0].encode("ascii"), self.page(values[1:])))


def _clock(t):
    hour, rest = divmod(t % 86400, 3600)
    minute, second = divmod(rest, 60)
    return f"{hour:02d}:{minute:02d}:{second:02d}"


def _shuttles(pick):
    names = ("bay", "clock", "departure", "destination", "line", "notice", "seconds")
    services = (
        ("A1", "Civic Square", "S01", "Skips West Gate. Use Central Library instead."),
        ("A2", "King's Wharf", "S02", "Last ferry connection is at the east pier."),
        ("B1", "Museum Park", "S03", "Express service. First stop is Hill Street."),
        ("B2", "North Station", "S04", "Bay changed from B4. Follow the blue signs."),
        ("C1", "Lake Road", "S05", "Stops at both Park and Ride sites."),
        ("C2", "Garden Loop", "S06", "Loop runs clockwise during event traffic."),
    )
    # Extra evening services leave two or three minutes apart across six bays.
    start = 60 * (23 * 60 + 45 + pick(6))
    departure = start + 60
    offset = pick(len(services))
    trips = []
    for i in range(20):
        trips.append((departure, services[(offset + i) % len(services)]))
        departure += 60 * (2 + pick(2))

    frames = []
    first = 0
    for tick in range(180):
        now = start + 10 * tick
        while trips[first][0] < now:
            first += 1
        due, (bay, destination, line, text) = trips[first + tick % 3]
        seconds = due - now
        if seconds <= 60:
            text = ("Departing now. " if seconds == 0 else "Final call. ") + text
        frames.append((bay, _clock(now), _clock(due)[:5], destination.ljust(20),
                       line, text.ljust(64), seconds))
    return names, frames, _ShuttleSign


def _delay(minutes):
    return (
        f"Local trains are running about {minutes} minutes late.\nCheck connections.",
        f"Les trains locaux ont environ {minutes} minutes de retard.\nVérifiez vos correspondances.",
        f"各駅停車は約{minutes}分遅れています。\n乗り継ぎをご確認ください。", 2, "R3",
    )


def _notices(pick):
    fields = ("en", "fr", "ja", "level", "line")
    names = ("clock",) + tuple(f"notice/{row}/{k}" for row in (1, 2, 3) for k in fields)
    names += ("station",)
    board = [
        _delay(15 + pick(5)),
        ("Use bay 8 instead of bay 6.\nFollow the blue signs.",
         "Départ du quai 8 au lieu du quai 6.\nSuivez les panneaux bleus.",
         "6番のりばから8番のりばに変更しました。\n青い案内表示に従ってください。", 2, "C5"),
        ('Buses skip "Garden Gate".\nUse the tram for this stop.',
         "Les bus ne desservent pas « Garden Gate ».\nPrenez le tram pour cet arrêt.",
         "バスは「Garden Gate」を通過します。\nこの停留所へは路面電車をご利用ください。", 3, "B7"),
        ("The east lift is closed.\nUse the lift by the café.",
         "L’ascenseur de l’aile Est ne fonctionne pas.\nUtilisez celui près du café.",
         "東側のエレベーターは休止中です。\nカフェ横のエレベーターをご利用ください。", 2, None),
        ("Extra trains run every 15 minutes after the concert.",
         "Après le concert, trains supplémentaires toutes les 15 minutes.",
         "終演後は15分間隔で臨時列車を運行します。", 1, "X9"),
        ("Ferry tickets are also valid on the harbour shuttle.",
         "Les billets de ferry sont aussi valables dans la navette du port.",
         "フェリーの乗船券で港のシャトルバスもご利用いただけます。", 1, "F2"),
        ("🚲 Take bicycles to the last carriage.",
         "🚲 Placez les vélos dans la dernière voiture.",
         "🚲 自転車は最後尾の車両にお持ち込みください。", 1, "T6"),
    ]
    revisions = {
        24: (0, _delay(10 + pick(3))),
        48: (1, ("Departures have returned to bay 6.",
                 "Les départs reprennent au quai 6.",
                 "6番のりばからの発車を再開しました。", 1, "C5")),
        72: (0, _delay(5 + pick(3))),
        96: (3, ("The east lift is back in service.",
                 "L’ascenseur côté est fonctionne à nouveau.",
                 "東側のエレベーターは運転を再開しました。", 1, None)),
        120: (0, ("Local trains are back on schedule.",
                  "Les trains locaux circulent à nouveau à l’heure.",
                  "各駅停車は平常通り運行しています。", 1, "R3")),
    }
    start = (17 * 60 + pick(30)) * 60
    offset = pick(len(board))
    frames = []
    for tick in range(144):
        if tick in revisions:
            slot, replacement = revisions[tick]
            board[slot] = replacement
        page = (board[(offset + tick + i) % len(board)] for i in range(3))
        rows = tuple(v for notice in page for v in notice)
        frames.append((_clock(start + 12 * tick), *rows, "Riverside – Hall A"))
    return names, frames, _Concourse


def cases(seed: int):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"shuttle-sign": _shuttles(pick), "concourse-notices": _notices(pick)}
