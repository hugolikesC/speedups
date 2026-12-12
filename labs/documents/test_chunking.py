"""Check chunking exactly with Python 3.10+, without external data."""
from binascii import crc32
from bisect import bisect_left, bisect_right
from hashlib import sha256
from itertools import product

if __package__:
    from .chunking import split_anchor, split_cdc, split_fixed
else:
    from chunking import split_anchor, split_cdc, split_fixed


def _check(condition, context):
    if not condition:
        raise AssertionError(context)


def _reference(data, low, target, high):
    """Slow oracle with no prefix skipping and explicit scalar positions."""
    indexes = [0]
    for char in data.decode("utf-8"):
        indexes.append(indexes[-1] + len(char.encode("utf-8")))
    table = {
        b: int(sha256(b"utf8-gear-v1" + bytes([b])).hexdigest()[:16], 16)
        for b in set(data)
    }
    start = 0
    result = []
    while start < len(data):
        limit = min(len(data), start + high)
        end = limit
        value = 0
        if target is not None:
            for length, byte in enumerate(data[start:limit], 1):
                value = (2 * value + table[byte]) % (2**64)
                if length < low:
                    continue
                span = target - low + 1
                threshold = 2**64 // (2 * span) if length < target else 3 * 2**64 // span
                if value < threshold:
                    end = indexes[bisect_left(indexes, start + length)]
                    break
        if end >= limit:
            end = indexes[bisect_right(indexes, limit) - 1]
        result.append(data[start:end])
        start = end
    return result


def _anchor_reference(data, low, target, high):
    """Test every position directly, with no projection page or motif search."""
    cuts = []
    start = 0
    span = target - low + 1
    while start < len(data):
        stop = min(len(data), start + high)
        end = stop
        for i in range(max(3, start + low), stop):
            if data[i-3] % 4 != 2 or data[i-2] % 4 != 0 or data[i-1] % 4 != 3:
                continue
            multiplier = 32 if i - start < target else 192
            if crc32(data[max(0, i-64):i]) < multiplier * 2**32 // span:
                end = i
                break
        while end < stop and 128 <= data[end] < 192:
            end += 1
        while end < len(data) and 128 <= data[end] < 192:
            end -= 1
        cuts.append(data[start:end])
        start = end
    return cuts


def _verify(chunks, data, low, high):
    _check(b"".join(chunks) == data, "reassembly")
    for i, piece in enumerate(chunks):
        _check(type(piece) is bytes and 0 < len(piece) <= high, "size or type")
        _check(piece.decode("utf-8").encode("utf-8") == piece, "scalar boundary")
        if i + 1 < len(chunks) and len(piece) < low:
            next_scalar = chunks[i + 1].decode("utf-8")[0].encode("utf-8")
            _check(len(piece) + len(next_scalar) > high, "unnecessary short cut")


def _example(data, low, target, high):
    fixed = list(split_fixed(data, high))
    actual = list(split_cdc(data, low, target, high))
    anchor = list(split_anchor(data, low, target, high))
    _verify(anchor, data, low, high)
    _check(anchor == _anchor_reference(data, low, target, high), "sparse anchor oracle")
    _verify(fixed, data, high, high)
    _verify(actual, data, low, high)
    _check(fixed == _reference(data, high, None, high), "fixed-size oracle")
    _check(actual == _reference(data, low, target, high), "Gear oracle")


def _invalid():
    rejected = 0
    for error, function, arguments in (
        (TypeError, split_fixed, ("text", 10)),
        (TypeError, split_anchor, (b"", 2, 3.0, 4)),
        (ValueError, split_anchor, (b"", 4, 3, 4)),
        (TypeError, split_cdc, (bytearray(), 2, 4, 8)),
        (TypeError, split_cdc, (b"", True, 2, 4)),
        (TypeError, split_cdc, (b"", 1, 2.5, 8)),
        (TypeError, split_fixed, (b"", 4.0)),
        (ValueError, split_fixed, (b"", 3)),
        (ValueError, split_cdc, (b"", 1, 3, 3)),
        (ValueError, split_cdc, (b"", 0, 2, 5)),
        (ValueError, split_cdc, (b"", 4, 3, 5)),
        (ValueError, split_cdc, (b"", 1, 6, 5)),
    ):
        try:
            list(function(*arguments))
        except error:
            rejected += 1
        else:
            raise AssertionError((function, arguments))
    for bad in (b"\x80", b"\xc0\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80",
                b"\xe0\x9f\x80", b"\xf0\x90", b"\x80" * 16, b"\xff"):
        for prefix in (b"", b"abc", b"valid first chunk"):
            data = prefix + bad
            for parts in (split_fixed(data, 4), split_cdc(data, 1, 3, 4),
                          split_anchor(data, 1, 3, 4)):
                try:
                    list(parts)
                except UnicodeDecodeError:
                    rejected += 1
                else:
                    raise AssertionError(("malformed UTF-8", data))
    return rejected


def _common_suffix(before, after):
    total = 0
    for a, b in zip(reversed(list(before)), reversed(list(after))):
        if a != b:
            break
        total += len(a)
    return total


def run() -> dict[str, int]:
    """Return deterministic counts. Any failed check raises AssertionError."""
    examples = 0
    for n in range(5):
        for text in product("aé文🚲", repeat=n):
            data = "".join(text).encode()
            for limits in ((1, 1, 4), (2, 4, 5), (4, 4, 4), (5, 6, 7), (7, 9, 9)):
                _example(data, *limits)
                examples += 1

    data = b"".join(
        sha256(str(i).encode()).hexdigest().encode() + " Α–文🚲\r\n".encode()
        for i in range(900)
    )
    for text in (data[:1536], "🚲".encode() * 100, b"x" * 1500,
                 "\ufeffe\u0301\0\r\n🧑‍🔬\U0010ffff".encode() * 50):
        for limits in ((63, 88, 97), (64, 130, 180), (65, 94, 182),
                       (67, 143, 211), (128, 128, 129), (257, 257, 257)):
            _example(text, *limits)
            examples += 1
    lengths = [len(c) for c in split_cdc(data[:1536], 67, 143, 211)]
    _check(lengths == [102, 118, 110, 83, 152, 160, 143, 198, 148, 94, 143, 85],
           "boundary regression")

    # Motif b"bds" has low-bit classes (2, 0, 3). Put the only occurrence
    # on each side of a page boundary with a multibyte scalar alongside.
    seam_count = 0
    page = 128 * 1024
    for delta in range(-2, 5):
        sample = b"a" * (page + delta) + b"bds" + "🚲".encode() + b"a" * 16
        for args in ((1, 1, page * 2), (3, 4, page + 6), (1, 1, page + 5)):
            chunks = list(split_anchor(sample, *args))
            _verify(chunks, sample, args[0], args[2])
            _check(chunks == _anchor_reference(sample, *args), ("page seam", delta))
            seam_count += 1
    for sample in (data * 4, b"bds" * 300, b"a" * (page * 2 + 2)):
        args = (128, 512, 1400)
        chunks = list(split_anchor(sample, *args))
        _verify(chunks, sample, args[0], args[2])
        _check(chunks == _anchor_reference(sample, *args), "candidate frequency")
        seam_count += 1

    # b"bds" and b"nhs" produce a candidate every three bytes. They
    # exercise different outcomes at the standard cut thresholds. An edit
    # near a previously repeated block must force an exact re-evaluation.
    repeat_checks = 0
    prefix = "🚲".encode() + b"a" * 59 + b"b"
    for payload, args in (
        (b"bds" * 32768, (1024, 2048, 4096)),
        (b"nhs" * 32768, (1024, 2048, 4096)),
        (b"nhs" * 7200 + b"X" + b"nhs" * 4200, (1024, 2048, 4096)),
        (b"nhs" * 1792 + "雨".encode() + b"nhs" * 1792, (63, 256, 513)),
        # At 67 bytes the cap bisects a scalar. The first 64-byte piece
        # repeats, but the second one has a different following scalar.
        ((prefix[:-1]+b"a") * 2 + b"abcdefgh", (64, 64, 67)),
        # The same 64-byte prefix with a selected cut inside that scalar.
        (prefix * 3 + b"abcdefgh", (64, 65, 67)),
        # With a short minimum the motif can span two identical pieces.
        (b"sabd" * 12, (1, 1, 4)),
        (b"a" * (page * 2 + 20), (64, 2048, 65536)),
    ):
        chunks = list(split_anchor(payload, *args))
        _verify(chunks, payload, args[0], args[2])
        _check(chunks == _anchor_reference(payload, *args), ("repeated blocks", args))
        repeat_checks += 1

    # The byte insertion changes offsets while leaving the rest of the text
    # identical. This is a reproducible example, not a universal reuse bound.
    changed = data[:205] + "🔎 edited ".encode() + data[205:]
    same_cdc = _common_suffix(split_cdc(data, 192, 384, 768),
                              split_cdc(changed, 192, 384, 768))
    same_anchor = _common_suffix(split_anchor(data, 192, 384, 768),
                                 split_anchor(changed, 192, 384, 768))
    same_fixed = _common_suffix(split_fixed(data, 384), split_fixed(changed, 384))
    _check((same_cdc, same_anchor, same_fixed) == (69322, 70714, 0), "edit locality")
    return {
        "oracle_triples": examples,
        "anchor_seam_and_density_checks": seam_count,
        "repeated_block_checks": repeat_checks,
        "rejections": _invalid(),
        "original_bytes": len(data),
        "cdc_equal_suffix_bytes": same_cdc,
        "anchor_equal_suffix_bytes": same_anchor,
        "fixed_equal_suffix_bytes": same_fixed,
    }


if __name__ == "__main__":
    print(run())
