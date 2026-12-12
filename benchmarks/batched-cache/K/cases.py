"""Small generated image and sound libraries for cold, ordered batches."""
from functools import partial
from random import Random
from struct import pack, unpack_from
from types import MappingProxyType


def _tile(draw):
    """Binary RGB Netpbm image with a rectangular foreground and uneven margins."""
    w, h = draw.choice(((16, 12), (16, 16), (24, 16), (24, 24), (32, 20)))
    paper = bytes(draw.randrange(160, 256) for _ in range(3))
    ink = bytes(draw.randrange(160) for _ in range(3))
    left, right = draw.randrange(1, w // 3), draw.randrange(1, w // 3)
    top, bottom = draw.randrange(1, h // 3), draw.randrange(1, h // 3)
    row = paper * left + ink * (w - left - right) + paper * right
    pixels = paper * (w * top) + row * (h - top - bottom) + paper * (w * bottom)
    return b"P6\n%d %d\n255\n" % (w, h) + pixels


def _swatch(images, name):
    """Return the thumbnail's average display RGB as a CSS color."""
    tile = images.get(name)
    if tile is None:
        return None
    pixels = tile.split(b"\n", 3)[3]
    n = len(pixels) // 3
    r = (sum(pixels[0::3]) + n // 2) // n
    g = (sum(pixels[1::3]) + n // 2) // n
    b = (sum(pixels[2::3]) + n // 2) // n
    return "#%02x%02x%02x" % (r, g, b)


def _catalog(draw):
    images, batches = {}, []
    for department in range(7):
        cards = []
        for style in range(12):
            base = f"catalog/{department}/{style}"
            main = base + ".ppm"
            images[main] = _tile(draw)
            # Most variants use the same photograph. Some have a second colorway.
            alternate = base + "-alt.ppm"
            variants = draw.randrange(3, 7)
            other = draw.randrange(1, variants) if draw.random() < 0.5 else 0
            if other:
                images[alternate] = _tile(draw)
            cards.extend([main] * (variants - other))
            cards.extend([alternate] * other)
        draw.shuffle(cards)
        # Advance a 20-card view by 14 cards, stopping at the last visible row.
        for start in range(0, len(cards), 14):
            batches.append(cards[start:start+20])
            if start + 20 >= len(cards):
                break
    return MappingProxyType(images), batches


def _chunk(tag, payload):
    return tag + pack("<I", len(payload)) + payload + (b"\0" if len(payload) % 2 else b"")


def _click(draw):
    """Little-endian PCM WAV with a short pulse and trailing silence."""
    channels = draw.choice((1, 2))
    rate = draw.choice((8000, 16000, 22050, 44100, 48000))
    width = draw.choice((1, 2))
    align = channels * width
    frames = draw.randrange(128, 1025)
    fmt = pack("<HHIIHH", 1, channels, rate, rate * align, align, 8 * width)
    chunks = _chunk(b"fmt ", fmt)
    if draw.random() < 0.4:
        chunks += _chunk(b"JUNK", bytes(draw.randrange(1, 32)))
    high, zero = (b"\xd0", b"\x80") if width == 1 else (pack("<h", 18000), b"\0\0")
    samples = high * (channels * 4) + zero * (channels * (frames - 4))
    chunks += _chunk(b"data", samples)
    return b"RIFF" + pack("<I", len(chunks) + 4) + b"WAVE" + chunks


def _duration(clips, name):
    """Read the duration of a generated PCM clip, rounded to milliseconds."""
    blob = clips.get(name)
    if blob is None:
        return None
    # The generated files always put a 16-byte PCM format chunk first.
    rate, align = unpack_from("<I4xH", blob, 24)
    pos = 36
    while pos + 8 <= len(blob):
        tag, size = unpack_from("<4sI", blob, pos)
        if tag == b"data":
            return (1000 * (size // align) + rate // 2) // rate
        pos += 8 + size + size % 2
    return None


def _library(draw):
    clips, batches = {}, []
    for collection in range(8):
        entries = []
        for number in range(draw.randrange(170, 251)):
            name = f"samples/{collection}/click-{number:03d}.wav"
            clips[name] = _click(draw)
            entries.append(name)
        for start in range(0, len(entries), 30):
            batches.append(entries[start:start+30])
        # A sound editor revisits selected takes after browsing the whole pack.
        batches.append(draw.sample(entries, draw.randrange(6, 17)))
    return MappingProxyType(clips), batches


def _fixtures(seed):
    source = Random(seed)
    yield _catalog(Random(source.getrandbits(64)))
    yield _library(Random(source.getrandbits(64)))


def cases(seed):
    """Yield the two applications in fixed order with fresh request lists."""
    sources = _fixtures(seed)
    images, cards = next(sources)
    yield "k-catalog-swatch", partial(_swatch, images), cards
    clips, pages = next(sources)
    yield "k-click-duration", partial(_duration, clips), pages
