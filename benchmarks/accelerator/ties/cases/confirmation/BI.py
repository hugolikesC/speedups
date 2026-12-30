from random import Random

TITLE = "Archive files by compound suffix and extraction size"
DESCRIPTION = ("Archive entries sort by file suffix including any compression extension, "
               "then by the number of 4 KiB blocks needed for the listed byte count.")

_FORMATS = (
    ".bib", ".c", ".cfg", ".cpp", ".css", ".csv", ".dat", ".diff",
    ".dxf", ".eps", ".geojson", ".gpx", ".h", ".html", ".ini", ".js",
    ".json", ".jsonl", ".kml", ".log", ".md", ".obj", ".ps", ".rst",
    ".rtf", ".sql", ".svg", ".tar", ".tex", ".tsv", ".txt", ".xml",
)
_COMPRESSION = ("", ".br", ".bz2", ".gz", ".lz4", ".xz", ".zst")


def make(n, seed):
    rng = Random(seed)
    groups = (n + 39) // 40
    codes = rng.sample(range(len(_FORMATS) * len(_COMPRESSION)), groups)
    rows = []
    for index, code in enumerate(codes):
        fmt, pack = divmod(code, len(_COMPRESSION))
        suffix = _FORMATS[fmt] + _COMPRESSION[pack]
        remaining = n - len(rows)
        later = groups - index - 1
        # Reserve between 16 and 64 files for each remaining suffix.
        low = max(16, remaining - 64 * later)
        high = min(64, remaining - 16 * later)
        count = rng.randint(low, high) if later else remaining
        for _ in range(count):
            path = f"set-{rng.randint(1, 24):02d}/entry-{len(rows) + 1:05d}{suffix}"
            byte_count = str(rng.getrandbits(rng.randint(10, 20)))
            rows.append((path, suffix, byte_count))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return (int(row[2]) + 4095) // 4096


def limit(n):
    return None
