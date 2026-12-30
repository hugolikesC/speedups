"""Independent two-key ranking workloads with opaque record identifiers."""

from random import Random


CASES = (
    "gates", "lidar", "render", "motors", "debate", "acoustic",
    "build", "bags", "byline", "parts", "captions", "recycling",
    "font", "tiles", "transponder", "sonar", "telemetry", "textures",
)


def _first(row):
    return row[0]


def _second(row):
    return row[1]


def _latest_start(row):
    return row[0] - sum(row[2])


def _deviation(row):
    # Squared deviations from the target in six vibration bands.
    target = (12, 30, 48, 41, 21, 7)
    return sum((x - y) ** 2 for x, y in zip(row[0], target))


def _opposition(row):
    return -sum(row[1])


def _energy(row):
    return -sum(x * x for x in row[1])


def _author(row):
    given, family = row[0]
    return " ".join((family + " " + given).casefold().split())


def _part(row):
    return "".join(ch for ch in row[0].upper() if ch.isalnum())


def _word_count(row):
    return sum(len(line.split()) for line in row[1])


def _reject_rate(row):
    return 1000 * row[1] // row[2]


def _tag(row):
    return bytes.fromhex(row[0])


def _beam(row):
    # Archive addresses have a 32-bit ping number and a 16-bit beam number.
    return row[0].to_bytes(4, "big") + row[2].to_bytes(2, "big")


def _ticks(row):
    return row[1] * 65536 + row[2]


def _blocks(row):
    return ((row[1] + 3) // 4) * ((row[2] + 3) // 4)


def make(code, n, seed):
    """Return a title, tuple of rows, two key functions and field declarations."""
    rng = Random(seed)
    pick, draw = rng.choice, rng.randrange
    left, right = _first, _second
    indices = range(n)

    if code == "gates":
        title = "Metro counts by quarter hour and gate address"
        # Most of each interval arrives together, with some late reports.
        data = ((max(0, i // 48 - draw(2)), draw(48).to_bytes(2, "big"), draw(500))
                for i in indices)
    elif code == "lidar":
        title = "Terrain survey returns by elevation in millimetres and flight strip"
        data = ((draw(-16000, 1800000), f"Run-{draw(32):02d}") for _ in indices)
    elif code == "render":
        title = "Render farm jobs by latest start and production code"
        left = _latest_start
        data = ((draw(2, 25) * 3600, f"P{draw(20):02d}", tuple(draw(5, 241) for _ in range(8)))
                for _ in indices)
    elif code == "motors":
        title = "Motor test traces by distance from a reference spectrum and bench"
        left = _deviation
        data = ((tuple(draw(128) for _ in range(6)), draw(12)) for _ in indices)
    elif code == "debate":
        title = "Debate league standings by losses then strongest opposition"
        right = _opposition
        data = ((draw(9), tuple(draw(9) for _ in range(8))) for _ in indices)
    elif code == "acoustic":
        title = "Acoustic events by sensor bank and decreasing signal energy"
        right = _energy
        data = ((i // 96 % 4, tuple(draw(-256, 256) for _ in range(12))) for i in indices)

    elif code == "build":
        title = "Build logs by timestamp and worker number"
        # Shards arrive newest first with entries in time order within each.
        offset = draw(100)
        data = ((f"2025-02-11T12:00:{59 - i // 128 % 60:02d}.{i % 128 * 7 + offset:03d}",
                 draw(16)) for i in indices)
    elif code == "bags":
        title = "Airport bag transfer board by destination and flight"
        airports = ("KIX", "PER", "AKL", "SYD", "ICN", "HKG", "MNL", "NRT")
        routes = ((draw(len(airports)), draw(12)) for _ in indices)
        data = ((airports[a], f"XT{701 + a * 12 + flight}") for a, flight in routes)
    elif code == "byline":
        title = "Contributor index by normalized family and given names then year"
        left = _author
        first = ("Ana", " Bo", "ELI", "Mae", "Jae", "ira", "Kim", "Jules", "Kai")
        last = ("Diaz", "NG", "Van  Rijn", " ng", "Khan", "Li", "de Lima", "Rossi")
        data = (((pick(first), pick(last)), draw(1980, 2026)) for _ in indices)
    elif code == "parts":
        title = "Connector cross references by normalized part code and source bin"
        left = _part
        data = ((f"{pick(('dX', 'DX', 'TR'))}{pick(('-', ' ', '.'))}{draw(1800):04d}",
                 draw(256).to_bytes(1, "big")) for _ in indices)
    elif code == "captions":
        title = "Subtitle translations by target locale and source word count"
        right = _word_count
        languages = ("es-MX", "fr-CA", "de-DE", "en-GB", "pt-BR")
        lines = ("One more step", "Wait", "What happens now", "Turn left", "We made it")
        scripts = (tuple(pick(lines) for _ in range(draw(2, 8))) for _ in indices)
        data = ((languages[i // 64 % len(languages)], s) for i, s in enumerate(scripts))
    elif code == "recycling":
        title = "Recycling loads by waste stream and rejects per thousand kilograms"
        right = _reject_rate
        streams = ("glass", "paper", "plastic", "metal")
        data = ((pick(streams), draw(120), draw(500, 2501)) for _ in indices)

    elif code == "font":
        title = "Font inspection report by OpenType table tag and face number"
        tags = (b"OS/2", b"cmap", b"head", b"hhea", b"maxp", b"name", b"post")
        first_face = draw(10000)
        data = ((tags[i % len(tags)], first_face + i // len(tags), draw(80, 5000))
                for i in indices)
    elif code == "tiles":
        title = "Raster tile cache by packed tile address and revision"
        start = draw(1 << 28)
        data = (((start + i // 2).to_bytes(6, "big"), draw(10)) for i in indices)
    elif code == "transponder":
        title = "Race timing records by decoded transponder ID and crossing time"
        left = _tag
        data = ((f"01 4A {draw(8):02X} {draw(256):02X}", i * 12 + draw(12)) for i in indices)
    elif code == "sonar":
        title = "Multibeam survey by packed ping and beam address then depth"
        left = _beam
        data = ((draw(500000), draw(100, 30000), draw(128)) for _ in indices)
    elif code == "telemetry":
        title = "Satellite telemetry by stream ID and reconstructed clock ticks"
        right = _ticks
        data = ((draw(12).to_bytes(2, "big"), i // 16, draw(65536)) for i in indices)
    elif code == "textures":
        title = "Texture atlas by compression format and number of four by four blocks"
        right = _blocks
        data = ((pick((b"DXT1", b"DXT3", b"DXT5")), draw(16, 2049), draw(16, 2049))
                for _ in indices)
    else:
        raise ValueError(code)

    fields = [0 if left is _first else None, 1 if right is _second else None]
    rows = []
    for i, values in enumerate(data):
        row = (*values, rng.getrandbits(96).to_bytes(12, "big"))
        if code == "telemetry" and i % 173 == 172:
            # A repeated packet is equal but has its own record identity.
            row = (*rows[-1],)
        rows.append(row)
    return title, tuple(rows), left, right, fields
