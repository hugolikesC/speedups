"""Small, deterministic inputs for exact document-revision reuse benchmarks.

At scale one there are four versions per family, about 96 KiB each. Generate
inputs before timing a transform. The generators read no files, have no
random state, and use only the Python standard library.
"""

from base64 import urlsafe_b64encode
from hashlib import shake_256
from unicodedata import category

_KIB = 1024
_TARGET = 96 * _KIB
_ASCII_CATEGORY = tuple(
    bytes(ord(category(chr(i))[column]) for i in range(128)) + bytes(128)
    for column in (0, 1)
)


def transform(block: bytes) -> bytes:
    """Render UTF-8 as ASCII HTML text, escaping quotes and non-ASCII scalars.

    Equal to html.escape(block.decode()).encode("ascii", "xmlcharrefreplace").
    The punctuation bytes never occur inside a UTF-8 multibyte sequence.
    Replacing them first lets ASCII input avoid a decode/encode round trip.
    Each substitution is scalar-local, so scalar-safe chunks concatenate
    exactly. Invalid UTF-8 raises UnicodeDecodeError.
    """
    escaped = (
        block.replace(b"&", b"&amp;")
        .replace(b"<", b"&lt;")
        .replace(b">", b"&gt;")
        .replace(b'"', b"&quot;")
        .replace(b"'", b"&#x27;")
    )
    if escaped.isascii():
        return escaped
    return escaped.decode("utf-8").encode("ascii", errors="xmlcharrefreplace")


def category_index(block: bytes) -> bytes:
    """Build a fixed-width Unicode General_Category index for text analysis.

    The category of scalar i occupies offsets 2*i and 2*i+1. Categories use
    the interpreter's Unicode database. No offset depends on the size of a
    previous UTF-8 chunk. Invalid UTF-8 raises UnicodeDecodeError.
    """
    if block.isascii():
        # Generate the two columns with byte translation and interleave them.
        out = bytearray(2 * len(block))
        out[::2] = block.translate(_ASCII_CATEGORY[0])
        out[1::2] = block.translate(_ASCII_CATEGORY[1])
        return bytes(out)
    return "".join(map(category, block.decode("utf-8"))).encode("ascii")


def _stream(label: str, size: int) -> bytes:
    """Printable, reproducible, high-entropy bytes for synthetic record IDs."""
    raw = shake_256(label.encode("ascii")).digest(3 * ((size + 3) // 4))
    return urlsafe_b64encode(raw)[:size]


def _repeated(target: int) -> list[bytes]:
    # Reuse complete sections from a small bank. Repeated prose and section
    # fingerprints provide both short and long unchanged spans.
    bank = []
    for section in range(32):
        tag = _stream(f"section-{section}", 88)
        bank.append(
            f"Field notes, section {section + 1:02d}. ".encode("ascii")
            + b'The observer records the first two readings as "open" and "close". '
            b"Enter both values in the daily register, then add a short note "
            b"on the condition of the instrument. If the readings differ by "
            b"more than 0.25, keep both and attach a second measurement. "
            b"Store the signed sheet in the archive with the sample's label. "
            b"Keep the receipt with the field copy until the next review. "
            b"The site coordinator checks the labels against the receipt "
            b"before collecting the original register. Archive reference <"
            + tag
            + b">."
        )
    count = target * len(bank) // sum(len(p) + 2 for p in bank)
    parts = [bank[i % len(bank)] for i in range(count)]
    versions = [b"\n\n".join(parts)]
    parts.insert(3, bank[11])
    versions.append(b"\n\n".join(parts))
    middle = len(parts) // 2
    parts[middle] = parts[middle].replace(b"0.25", b"0.20")
    versions.append(b"\n\n".join(parts))
    parts.insert(5, parts.pop(-7))
    versions.append(b"\n\n".join(parts))
    return versions


def _long_insertion(target: int) -> list[bytes]:
    # One paragraph of distinct 31-character identifiers. None of the three
    # insertions preserves a power-of-two alignment of the following bytes.
    stream = _stream("single-paragraph", target)
    doc = b" ".join(stream[i : i + 31] for i in range(0, target, 32))
    versions = [doc]
    for at, edit in (
        (32 * 7, b"[new]"),
        (target // 3, b"[see revised manifest] "),
        (target // 2, b" corrected "),
    ):
        doc = doc[:at] + edit + doc[at:]
        versions.append(doc)
    return versions


def _near_identical(target: int) -> list[bytes]:
    # Fixed-width log rows. Revisions overwrite three fields, leaving all
    # subsequent offsets unchanged. A fixed-size partition can do well here.
    stream = _stream("measurement-log", target)
    rows = [
        b"reading=000.00  status=held  source=<" + stream[i : i + 57] + b">\n"
        for i in range(0, target, 96)
    ]
    versions = [b"".join(rows)]
    for revision in range(1, 4):
        for index in (revision, len(rows) // 2 + revision, -revision):
            value = f"{revision:03d}.{(index * 13) % 100:02d}".encode("ascii")
            rows[index] = rows[index].replace(b"000.00", value, 1)
        versions.append(b"".join(rows))
    return versions


def _no_reuse(target: int) -> list[bytes]:
    # A fresh payload in every version. Only the single-byte line separator
    # is a recurring field. No boilerplate, headers, or fixed-width padding.
    versions = []
    for version in range(4):
        raw = _stream(f"independent-{version}", target)
        versions.append(b"\n".join(raw[i : i + 95] for i in range(0, target, 96)))
    return versions


def _unicode(target: int) -> list[bytes]:
    # Keep both composed and decomposed forms. Some boundaries can lie inside
    # a displayed grapheme or between CR and LF, but never inside a scalar.
    lines = (
        "Café & cafe\u0301 — two spellings for the register. ",
        "東京の観測記録を照合します。測定値 < 10\u202f°C. ",
        "Αθήνα · الرياض · ירושלים · சென்னை. ",
        "👩🏽\u200d💻  🇦🇺  «révisé»  “approved”  🗂️",
    )
    text = "".join(lines).encode("utf-8")
    rows = []
    size = 0
    while size < target:
        i = len(rows)
        row = _stream(f"unicode-{i}", 24) + b" " + text
        row += b"\r\n\r\n" if i % 2 else b"\n\n"
        rows.append(row)
        size += len(row)
    versions = [b"".join(rows)]
    rows.insert(2, "追記 🧭\r\n\r\n".encode("utf-8"))
    versions.append(b"".join(rows))
    mid = len(rows) // 2
    rows[mid] = rows[mid].replace("é".encode(), "e\u0301".encode(), 1)
    versions.append(b"".join(rows))
    rows[-3] = rows[-3].replace("👩🏽\u200d💻".encode(), "🧑\u200d🔬".encode())
    versions.append(b"".join(rows))
    return versions


def workloads(scale: int = 1) -> dict[str, list[bytes]]:
    """Build five ordered revision histories. Positive integer scale only."""
    if type(scale) is not int:
        raise TypeError("scale must be an integer")
    if scale < 1:
        raise ValueError("scale must be positive")
    target = _TARGET * scale
    return {
        "repeated_paragraphs": _repeated(target),
        "long_insertion": _long_insertion(target),
        "near_identical": _near_identical(target),
        "no_reuse": _no_reuse(target),
        "unicode": _unicode(target),
    }


def gallery(scale: int = 1, versions: int = 12) -> list[bytes]:
    """Multilingual gallery programme with three distant schedule edits per update.

    Four daily tours share the same localized notices across forty days at
    scale one. Each event has its own day, time and room. Updates change
    three start times in five-minute increments without resizing lines. This history
    is separate from workloads() so its version count can vary independently.
    """
    for name, value in (("scale", scale), ("versions", versions)):
        if type(value) is not int:
            raise TypeError(f"{name} must be an integer")
        if value < 1:
            raise ValueError(f"{name} must be positive")
    tours = (
        ("Landscape & light", "風景と光", "المناظر الطبيعية والضوء", "Paisaje y luz"),
        ("Clay & glaze", "陶土と釉薬", "الطين والطلاء", "Arcilla y esmalte"),
        ("Textiles", "織物", "المنسوجات", "Tejidos"),
        ("Modern sculpture", "現代彫刻", "النحت الحديث", "Escultura moderna"),
    )
    notices = []
    for _, ja, ar, es in tours:
        notice = (
            f"「{ja}」のガイドツアーです。開始の五分前に展示室の入口にお集まりください。"
            "写真撮影の際はフラッシュを使用しないでください。\n"
            f"جولة إرشادية حول {ar}. نلتقي عند مدخل القاعة قبل خمس دقائق من بداية الجولة. "
            "يُرجى عدم استخدام الفلاش عند التصوير.\n"
            f"Visita guiada «{es}». Nos reunimos a la entrada de la sala cinco minutos "
            "antes del inicio. Se permite hacer fotos sin flash.\n\n"
        )
        notices.append(notice.encode("utf-8"))

    def entry(index: int, minute: int) -> bytes:
        day, slot = divmod(index, len(tours))
        title = tours[slot][0]
        header = (
            f"Day {day + 1} · {10 + 2 * slot:02d}:{minute:02d} · Room {slot + 1} · {title}\n\n"
        )
        return header.encode("utf-8") + notices[slot]

    days = 40 * scale
    records = [entry(i, 0) for i in range(days * len(tours))]
    docs = [b"".join(records)]
    for revision in range(versions - 1):
        cycle, offset = divmod(revision, days)
        minute = 5 * (cycle + 1) % 60
        for index in (offset, len(records) // 2 + offset, len(records) - 1 - offset):
            records[index] = entry(index, minute)
        docs.append(b"".join(records))
    return docs
