"""Public adaptive benchmark fixtures, with their original data seed."""
from datetime import datetime
import hashlib
import json
import math
import random
import unicodedata
import zlib
from xml.etree import ElementTree


def read_json(blob):
    return sum(x["qty"] * x["unit"] for x in json.loads(blob))


def read_xml(blob):
    return tuple(int(row.get("qty")) for row in ElementTree.fromstring(blob))


def unpack(blob):
    return hashlib.blake2b(zlib.decompress(blob), digest_size=16).digest()


def normalize(label):
    return " ".join(unicodedata.normalize("NFKC", label).casefold().split())


def parse_time(label):
    return datetime.strptime(label, "%Y-%m-%d %H:%M:%S")


def fixtures():
    rng = random.Random(33018)

    def mix(values, count):
        out = [values[i % len(values)] for i in range(count)]
        rng.shuffle(out)
        return out

    yield "cheap_unique", abs, list(range(-100000, 0))
    yield "cheap_repeated", abs, mix(list(range(-16, 0)), 100000)
    labels = ["  Café   COTON " + str(i) + "  Ｃｏｌｏｕｒ  " for i in range(16)]
    yield "unicode_labels", normalize, mix(labels, 16384)
    stamps = [f"2026-07-{i//24+1:02d} {i%24:02d}:36:00" for i in range(256)]
    yield "timestamps", parse_time, mix(stamps, 4096)
    boxes = [json.dumps([{"qty": (i + j) % 7, "unit": j} for j in range(64)]).encode()
             for i in range(7)]
    yield "json_totals", read_json, mix(boxes, 2048)
    manifests = ["<delivery>" + "".join(f'<sku qty="{i+j}"/>' for j in range(16))
                 + "</delivery>" for i in range(64)]
    yield "xml_manifest", read_xml, mix(manifests, 2048)
    # The same data in distinct objects also exercises value-based matching.
    blocks = [zlib.compress(rng.randbytes(16384), 1) for _ in range(256)]
    yield "compressed_blocks", unpack, [memoryview(b).tobytes() for b in mix(blocks[:32], 1024)]
    yield "compressed_unique", unpack, blocks
    numbers = [rng.getrandbits(8192) for _ in range(64)]
    yield "integer_roots", math.isqrt, mix(numbers, 2048)
    yield "unique_then_hot", read_xml, manifests + [manifests[0]] * 1984
    yield "hot_then_unique", abs, [7] * 64 + list(range(8, 100008))
