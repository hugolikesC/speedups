"""Check every generated answer against a separate implementation."""
from hashlib import sha256
from itertools import product
import json
from string import ascii_letters, digits

from cases import cases, highlight, page_count


# One digest per stream covers its name, request boundaries, texts and answers.
EXPECTED = {
    131047: (
        "56b81354994a04bac1ba410ceaff27b0648b5ba5c22c089410ac91d262537a1c",
        "9a0d0df987061d229cc8200c0fe43614519f97922cbb812b07a3c3427990c8c5",
    ),
    700823: (
        "43e478bc4baf099e3d25f59f9c5acfd9cb81b00cee9f9f9dcb4a37b96e5f1075",
        "96df74be2301c515eb15522557aea041082d1d602484883ecdbaecb751aeb8bd",
    ),
}
WORDS = "and as between by case desc else end from group having in join limit on order select then when where".split()


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def scan(text):
    """Scan forward by hand, consuming doubled quotes inside a quoted token."""
    i = 0
    styles = []
    while i < len(text):
        start = i
        ch = text[i]
        i += 1
        if text.startswith("--", start):
            tag, i = "C", len(text)
        elif ch in ("'", '"'):
            tag = "S" if ch == "'" else "I"
            while True:
                end = text.find(ch, i)
                require(end >= 0, "unterminated quote")
                i = end + 1
                if i == len(text) or text[i] != ch:
                    break
                i += 1
        elif ch in ascii_letters + "_":
            tag = "I"
            while i < len(text) and text[i] in ascii_letters + digits + "_":
                i += 1
            if text[start:i].lower() in WORDS:
                tag = "K"
        elif ch in digits:
            tag = "N"
            while i < len(text) and text[i] in digits:
                i += 1
            if i + 1 < len(text) and text[i] == "." and text[i + 1] in digits:
                i += 1
                while i < len(text) and text[i] in digits:
                    i += 1
        else:
            tag = "."
        styles.append(tag * (i - start))
    return "".join(styles).encode("ascii")


def expand(text):
    """Expand the bounded ranges directly into a set of page numbers."""
    pages = set()
    for piece in text.split(","):
        nums = piece.split("-")
        require(1 <= len(nums) <= 2 and all(n.isascii() and n.isdecimal() for n in nums),
                "bad page syntax")
        lo, hi = int(nums[0]), int(nums[-1])
        require(1 <= lo <= hi <= 300, "page outside fixture bounds")
        pages.update(range(lo, hi + 1))
    return len(pages)


def examples():
    require(highlight("sELect 42.5, qty") == b"KKKKKK.NNNN..III", "simple styles")
    for text in ("", "-- 'text", "x1_y + 31.04", "'a--b''c' -- note", '"a""b"', "'Café'"):
        require(highlight(text) == scan(text), "quoted styles")
    parts = [str(a) if a == b else f"{a}-{b}" for a in range(1, 7) for b in range(a, 7)]
    for left, right in product(parts, repeat=2):
        text = left + "," + right
        require(page_count(text) == expand(text), "overlapping pages")


def verify(seed):
    streams = list(cases(seed))
    replay = list(cases(seed))
    require(len(streams) == len(replay) == 2, "two applications")
    for j, (name, fn, batches) in enumerate(streams):
        expected_name, reference, kind = (("i-highlights", scan, bytes), ("i-pages", expand, int))[j]
        other_name, other_fn, other_batches = replay[j]
        require(type(name) is str and name == expected_name == other_name, "application name")
        require(type(batches) is list and 5 <= len(batches) <= 100, "batch count")
        require(batches == other_batches and batches is not other_batches, "batch replay")
        require(all(type(b) is list and b is not b2 for b, b2 in zip(batches, other_batches)),
                "fresh request lists")
        require(len({id(batch) for batch in batches}) == len(batches), "distinct batch lists")
        if name == "i-pages":
            long_forms = [text for batch in batches for text in batch if "," in text]
            require(len(long_forms) == len(set(long_forms)), "repeated multipart selection")
        packed = []
        seen = set()
        count = 0
        for batch in batches:
            group = []
            for text in batch:
                require(type(text) is str, "ID type")
                value = fn(text)
                require(type(value) is kind and value == reference(text), "reference disagreement")
                require(other_fn(text) == value, "answer replay")
                seen.add(text)
                count += 1
                group.append([text, value.hex() if kind is bytes else value])
            packed.append(group)
        require(300 <= count <= 4500, "stream size")
        body = json.dumps([name, packed], separators=(",", ":"), ensure_ascii=True)
        require(sha256(body.encode("ascii")).hexdigest() == EXPECTED[seed][j], "fixture digest")
        print(seed, name, len(batches), "batches,", count, "requests,", len(seen), "distinct IDs")


if __name__ == "__main__":
    examples()
    for seed in EXPECTED:
        verify(seed)
