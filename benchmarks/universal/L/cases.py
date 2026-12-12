"""Fresh audio clips, image strips and archive pages for binary batch tests."""
from functools import partial
from hashlib import shake_256
from operator import itemgetter
from struct import pack, unpack_from
from zlib import adler32, decompress


def _copy(data):
    # A full slice of bytes may return the original object with a cached hash.
    return memoryview(data).tobytes()


def _wave_info(clip):
    """Read the format and frame count of a canonical PCM WAVE clip."""
    channels, rate, stride, bits, size = unpack_from("<HI4xHH4xI", clip, 22)
    return rate, channels, bits, size // stride


def _clips(source):
    bank = []
    rates = shake_256(b"rates/" + source).digest(152)
    for cue in range(152):
        channels = 1 + ((cue >> 2) & 1)
        stride = 2 * channels
        rate = (8000, 16000, 24000, 48000)[rates[cue] & 3]
        frames = (64, 256, 1024, 2048)[cue & 3]
        n = stride * frames
        header = pack("<4sI8sIHHIIHH4sI", b"RIFF", 36 + n, b"WAVEfmt ",
                      16, 1, channels, rate, rate * stride, stride, 16, b"data", n)
        first = pack("<H", cue)
        bank.append(header + first + shake_256(source + first).digest(n-2))
    # Each scene contains 120 common effects and eight exclusive clips.
    clips = []
    for scene in range(4):
        for i in range(128):
            slot = (37 * i + 23 * scene) % 128
            cue = slot if slot < 120 else slot + 8 * scene
            clips.append(_copy(bank[cue]))
    return clips


def _unpack_strip(record):
    """Decode a complete PackBits strip from a trusted image record."""
    data = record[3]
    out = bytearray()
    pos = 0
    while pos < len(data):
        tag = data[pos]
        pos += 1
        if tag < 128:
            end = pos + tag + 1
            out.extend(data[pos:end])
            pos = end
        elif tag > 128:
            out.extend(data[pos:pos+1] * (257-tag))
            pos += 1
    return bytes(out)


def _strip(edition, number):
    # Each 64-pixel row has a textured foreground between two flat margins.
    pixels = shake_256(edition + bytes([number])).digest(16 * 18)
    encoded = bytearray()
    for y in range(16):
        p = 18 * y
        left = 4 + pixels[p] % 32
        width = 2 + pixels[p+1] % 15
        right = 64 - left - width
        encoded.extend((257-left, 0, width-1))
        encoded.extend(pixels[p+2:p+2+width])
        encoded.extend((257-right, 0))
    return bytes(encoded)


def _sheets(source):
    edition = shake_256(b"edition/" + source).digest(8)
    # Twelve strips per sheet. Three vary by sheet and nine reuse artwork.
    common = [_strip(edition, i) for i in range(9)]
    records = []
    for page in range(16):
        for slot in range(12):
            group, offset = divmod(slot, 4)
            if offset == 3:
                number = 9 + 3 * page + group
                encoded = _strip(edition, number)
            else:
                number = 3 * group + offset
                encoded = _copy(common[number])
            records.append([page, slot, (_copy(edition), number), encoded])
    return records


def _page(source, number, size):
    # Specify the DEFLATE stream directly to keep the wire bytes independent
    # of compressor version. First emit a stored block ending in a zero.
    copies = size // 512
    used = size - copies * 258
    tag = pack(">H", number)
    prefix = tag + shake_256(source + tag).digest(used-3) + b"\0"
    stored = pack("<BHH", 0, used, 65535-used) + prefix
    # Final fixed-Huffman block. Symbol 285 and distance code 0 copy 258
    # zeros at distance one. End with symbol 256. Pack in transmission order.
    bits = "110" + "1100010100000" * copies + "0000000"
    final = int(bits[::-1], 2).to_bytes((len(bits)+7)//8, "little")
    checksum = adler32(prefix + bytes(size-used))
    return b"\x78\x01" + stored + final + pack(">I", checksum)


def _volumes(source):
    # Small directory pages recur across volumes. The large data pages vary.
    common = [_page(source, i, size) for i, size in
              enumerate((512, 1024, 2048, 512, 1024, 2048))]
    pages = []
    for volume in range(16):
        pages.extend(_copy(p) for p in common)
        pages.append(_page(source, 6+2*volume, 8192))
        pages.append(_page(source, 7+2*volume, 16384))
    return pages


def cases(seed):
    """Yield three deterministic factories. Only the immutable seed is retained."""
    # Hexadecimal also handles integer seeds beyond the decimal digit limit.
    source = (hex(seed) if isinstance(seed, int) else ascii(seed)).encode("ascii")
    yield "l-wave-info", _wave_info, partial(_clips, source), None
    yield "l-packbits", _unpack_strip, partial(_sheets, source), itemgetter(2)
    yield "l-page-inflate", decompress, partial(_volumes, source), None
