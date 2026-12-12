"""Standalone deterministic tests for workloads.py, including split safety."""

from html import escape, unescape
from unicodedata import category

if __package__:
    from .workloads import category_index, gallery, transform, workloads
else:
    from workloads import category_index, gallery, transform, workloads


def _check_unique_windows(versions: list[bytes]) -> None:
    """Certify disjoint 32-byte spans, including unaligned CDC cuts.

    Each 32-byte span includes a 16-byte word aligned on a multiple of 16.
    Any duplicate span would repeat that word at a different position, either
    aligned (first pass) or unaligned (second pass).
    """
    aligned = set()
    for doc in versions:
        for i in range(0, len(doc) - 15, 16):
            block = doc[i : i + 16]
            assert block not in aligned
            aligned.add(block)
    for doc in versions:
        for i in range(len(doc) - 15):
            if i % 16:
                assert doc[i : i + 16] not in aligned


def _check_histories(data: dict[str, list[bytes]]) -> None:
    assert set(data) == {
        "repeated_paragraphs",
        "long_insertion",
        "near_identical",
        "no_reuse",
        "unicode",
    }
    assert sum(len(doc) for versions in data.values() for doc in versions) <= 2**21
    for versions in data.values():
        assert len(versions) == len(set(versions)) == 4
        assert all(
            type(doc) is bytes and 90 * 1024 < len(doc) < 104 * 1024
            for doc in versions
        )

    for doc in data["repeated_paragraphs"]:
        parts = doc.split(b"\n\n")
        assert len(parts) > 4 * len(set(parts))

    versions = data["long_insertion"]
    assert not any(b"\n" in doc or b"\r" in doc for doc in versions)
    words = versions[0].split()
    assert len(words) == len(set(words))
    _check_unique_windows(versions[:1])
    for before, after in zip(versions, versions[1:]):
        extra = len(after) - len(before)
        assert 0 < extra < 32 and extra % 2 == 1
        start = next(i for i, (a, b) in enumerate(zip(before, after)) if a != b)
        assert 0 < start < len(before) * 2 // 3
        assert after[start + extra:] == before[start:]

    versions = data["near_identical"]
    for before, after in zip(versions, versions[1:]):
        assert len(before) == len(after)
        offsets = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
        assert 3 <= len(offsets) < 32
        assert offsets[-1] - offsets[0] > 0.95 * len(before)

    _check_unique_windows(data["no_reuse"])

    text = data["unicode"][0].decode()
    assert all(s in text for s in ("é", "e\u0301", "東京", "👩🏽\u200d💻", "\r\n", "\n\n"))


def _check_transform(data: dict[str, list[bytes]]) -> None:
    sample = "<\"&'>\r\nÉe\u0301👩🏽\u200d💻"
    assert transform(b"") == b""
    assert transform(sample.encode()) == (
        b"&lt;&quot;&amp;&#x27;&gt;\r\n&#201;e&#769;&#128105;&#127997;&#8205;&#128187;"
    )
    assert category_index(b"") == b""
    assert category_index("Az4 🧭".encode()) == b"LuLlNdZsSo"
    ascii_text = bytes(range(128))
    assert category_index(ascii_text) == "".join(
        category(chr(i)) for i in ascii_text
    ).encode("ascii")
    for i in range(len(sample) + 1):
        left = transform(sample[:i].encode())
        right = transform(sample[i:].encode())
        assert left + right == transform(sample.encode())
        index = category_index(sample[:i].encode()) + category_index(sample[i:].encode())
        assert index == category_index(sample.encode())
    for invalid in (b"\x80", b"\xf0\x9f", b"\xed\xa0\x80"):
        for fn in (transform, category_index):
            try:
                fn(invalid)
            except UnicodeDecodeError:
                pass
            else:
                raise AssertionError("accepted invalid UTF-8")

    for versions in data.values():
        for doc in versions:
            text = doc.decode("utf-8")
            expected = transform(doc)
            assert unescape(expected.decode("ascii")) == text
            assert expected == escape(text).encode("ascii", "xmlcharrefreplace")
            index = "".join(category(c) for c in text).encode("ascii")
            assert len(index) == 2 * len(text)
            assert category_index(doc) == index
            # Fixed scalar chunks deliberately cut through paragraphs,
            # graphemes, HTML-sensitive phrases and mixed line endings.
            parts = [text[i : i + 257].encode() for i in range(0, len(text), 257)]
            assert b"".join(map(transform, parts)) == expected
            assert b"".join(map(category_index, parts)) == index


def _check_gallery() -> None:
    history = gallery()
    assert len(history) == len(set(history)) == 12
    assert history[:1] == gallery(versions=1)
    assert history == gallery(1, 12)
    assert 90 * 1024 < len(history[0]) < 104 * 1024
    assert len(gallery(2, 1)[0]) > 1.95 * len(history[0])

    # Each event has one distinct schedule header and a reusable notice.
    # Check one full update cycle plus the first rescheduled event.
    previous = None
    for doc in gallery(1, 42):
        assert len(doc) == len(history[0])
        fields = doc.decode().split("\n\n")
        assert fields.pop() == ""
        headers, notices = fields[::2], fields[1::2]
        assert len(headers) == len(set(headers)) == 160
        assert len(notices) == 160 and len(set(notices)) == 4
        if previous is not None:
            old_headers, old_notices = previous
            assert old_notices == notices
            changes = [
                i for i, value in enumerate(headers) if value != old_headers[i]
            ]
            assert len(changes) == 3
            assert changes[-1] - changes[0] > len(headers) // 2
        previous = headers, notices

    for args, expected in (
        ((True, 1), TypeError),
        ((1, 2.0), TypeError),
        ((0, 1), ValueError),
        ((1, -1), ValueError),
    ):
        try:
            gallery(*args)
        except expected:
            pass
        else:
            raise AssertionError("invalid gallery parameter accepted")


def run() -> None:
    """Run without a test framework. Raise on the first discrepancy."""
    if not __debug__:
        raise RuntimeError("Run the tests with Python assertions enabled")
    data = workloads()
    assert data == workloads(1)
    _check_histories(data)
    _check_transform(data)
    _check_gallery()
    for name, versions in workloads(2).items():
        for small, large in zip(data[name], versions, strict=True):
            assert abs(len(large) - 2 * len(small)) < 1024
    for value, error in (
        (0, ValueError),
        (-1, ValueError),
        (True, TypeError),
        (1.5, TypeError),
        ("2", TypeError),
    ):
        try:
            workloads(value)
        except error:
            pass
        else:
            raise AssertionError("invalid scale accepted")


if __name__ == "__main__":
    run()
    print("Document workloads and scalar-safe transforms passed")
