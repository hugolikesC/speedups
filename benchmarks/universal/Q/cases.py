"""Three independent batches of operations on generated in-memory files."""

from functools import partial
from hashlib import shake_256
import json


def _status_class(row):
    """Return the hundreds digit of a valid status-first access log row."""
    return row[0] - 48


def _access_rows(seed):
    statuses = (200, 200, 200, 200, 200, 200, 200, 201, 204, 206,
                301, 304, 400, 404, 429, 503)
    routes = (b"images", b"articles", b"profiles", b"products")
    data = shake_256(b"access/" + seed).digest(2048 * 6)
    rows = []
    for i in range(2048):
        # Eight records overlap at each boundary between 256-row pages.
        seq = i - 8 * (i // 256)
        pos = 6 * seq
        a, b, c, d, e, f = data[pos:pos + 6]
        status = statuses[a % len(statuses)]
        size = 0 if status in (204, 304) else 256 * e + f
        rows.append(b"%d\tGET\t/%s/%d\t%d\t%08x\n" %
                    (status, routes[b % 4], 256 * c + d, size, seq))
    return rows


def _icon_levels(data):
    """Return the dimensions and 16 brightness counts of a canonical P5 image."""
    magic, dimensions, maximum, pixels = data.split(b"\n", 3)
    width, height = map(int, dimensions.split())
    if magic != b"P5" or maximum != b"255" or width * height != len(pixels):
        raise ValueError("expected a canonical binary grayscale image")
    levels = [0] * 16
    for value in pixels:
        levels[value >> 4] += 1
    return width, height, tuple(levels)


def _icon_files(seed):
    state = int.from_bytes(shake_256(b"icons/" + seed).digest(4), "big")

    def draw():
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return state

    icons = []
    for i in range(48):
        # The first six pattern bits distinguish all 48 mirrored designs.
        pattern = (draw() & ~63) | i
        ink = (draw() >> 24) % 160
        image = bytearray(b"P5\n16 16\n255\n")
        for y in range(8):
            half = bytes(ink if pattern & (1 << (4 * y + x)) else 255
                         for x in range(4) for _ in range(2))
            image.extend((half + half[::-1]) * 2)
        icons.append(image)

    order = list(range(48)) * 4 + list(range(8)) * 24
    for i in range(len(order) - 1, 0, -1):
        j = (draw() * (i + 1)) >> 32
        order[i], order[j] = order[j], order[i]
    return [bytes(icons[i]) for i in order]


def _manifest_key(record):
    return record["manifest"], record["budget"]


def _overage(record):
    """For an oversized package return its id, excess bytes and largest file."""
    manifest = json.loads(record["manifest"])
    sizes = manifest["files"]
    excess = sum(sizes.values()) - record["budget"]
    if excess <= 0:
        return None
    return manifest["package"], excess, max(sizes, key=sizes.get)


def _installations(seed):
    # 8 global packages, 8 more per four hosts, 16 unique to each host.
    catalog = []
    for package in range(8 + 6 * 8 + 24 * 16):
        count = 3 + package % 16
        data = shake_256(b"files/" + seed + package.to_bytes(2, "big")).digest(2 * count)
        sizes = {f"part-{i}.dat": 16384 + 256 * (data[2 * i] & 127) + data[2 * i + 1]
                 for i in range(count)}
        text = json.dumps({"package": package, "files": sizes}, separators=(",", ":"))
        catalog.append(text.encode("ascii"))

    rows = []
    for host in range(24):
        budget = (192 if host % 2 else 384) * 1024
        group = 8 + 8 * (host // 4)
        local = 56 + 16 * host
        for package in (*range(8), *range(group, group + 8), *range(local, local + 16)):
            rows.append({"host": host, "budget": budget,
                         "manifest": catalog[package].decode("ascii")})
    return rows


def cases(seed):
    """Yield (name, operation, fresh list factory, optional key projection)."""
    material = str(seed).encode("utf-8")
    yield "q-http-status", _status_class, partial(_access_rows, material), None
    yield "q-icons", _icon_levels, partial(_icon_files, material), None
    yield "q-manifests", _overage, partial(_installations, material), _manifest_key
