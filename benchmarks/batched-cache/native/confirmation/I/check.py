"""Verify both images against independent pixel calculations."""
from fractions import Fraction
from hashlib import sha256
import json

from cases import blend, cases, lookup


# Digests cover the names, scanline boundaries and ordered input codes.
EXPECTED = {
    325741: (
        "856e54fde06beb4c9385058d9703676609a8c92b059182adece14193f10a28fd",
        "afc5fe8f6d15844c8a3a2a1d2562be3dc5fdb1b23c6fba0057dfa9806f248ad3",
    ),
    918353: (
        "8a7064c83652ffda03500b6861e213ebcc2704e72201bf7db8b3cba11f915287",
        "526487f8407b4b05e594df888a6946949602c333eb5f33eb5357c219268d27d4",
    ),
}


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def cube(code):
    index = int(code, 16)
    require(len(code) == 2 and index < 216, "palette code")
    return bytes((index // step % 6) * 51 for step in (36, 6, 1))


def composite(code):
    require(len(code) in range(6, 71, 8), "layer count")
    result = [int(code[i:i + 2], 16) for i in (0, 2, 4)]
    for start in range(6, len(code), 8):
        word = int(code[start:start + 8], 16)
        opacity = Fraction(word & 255, 255)
        for channel, shift in enumerate((24, 16, 8)):
            ink = (word >> shift) & 255
            delta = ink - result[channel]
            # The odd denominator rules out half-integer ties.
            result[channel] += round(delta * opacity)
    return bytes(result)


def verify(seed):
    streams = list(cases(seed))
    replay = list(cases(seed))
    require(len(streams) == len(replay) == 2, "two streams")
    specs = (("i-twill", 72, 24, cube), ("i-dabs", 30, 40, composite))
    for j, (name, height, width, oracle) in enumerate(specs):
        label, evaluate, rows = streams[j]
        label2, evaluate2, rows2 = replay[j]
        require(type(label) is str and label == name == label2, "stream order")
        require(type(rows) is list and len(rows) == height, "row count")
        require(rows == rows2 and rows is not rows2, "repeatable scan")
        require(len({id(row) for row in rows}) == height, "distinct rows")
        keys = []
        for row, copy in zip(rows, rows2):
            require(type(row) is list and len(row) == width and row is not copy, "row shape")
            for key in row:
                require(type(key) is str and bytes.fromhex(key).hex() == key, "pixel key")
                value = evaluate(key)
                require(type(value) is bytes and value == oracle(key), "pixel color")
                require(evaluate2(key) == value, "replayed color")
                keys.append(key)
        payload = json.dumps([label, rows], separators=(",", ":")).encode("ascii")
        require(sha256(payload).hexdigest() == EXPECTED[seed][j], "ordered input digest")
        print(seed, name, len(rows), "rows,", len(keys), "pixels,", len(set(keys)), "distinct keys")


if __name__ == "__main__":
    for index in range(216):
        token = f"{index:02x}"
        require(lookup(token) == cube(token), "palette entry")
    require(blend("000000" + "0101017f" * 2) == bytes(3), "round after each layer")
    require(blend("ffffff336699ff00000000") == bytes((51, 102, 153)), "opaque then clear")
    for current_seed in EXPECTED:
        verify(current_seed)
