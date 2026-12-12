"""Reproduce the fixed-width stream and suffix comparisons in frontcode.md."""
import random
from statistics import median
import sys
import time
import zlib

if __package__:
    from .frontcode import Archive, encode
else:
    from frontcode import Archive, encode


def timed(f):
    times = []
    for _ in range(5):
        start = time.process_time_ns()
        result = f()
        times.append(time.process_time_ns() - start)
    return result, round(median(times) / 1e6, 3)


def batch(blob, indices):
    archive = Archive(blob)
    return [archive[i] for i in indices]


def check_lengths():
    # Force a literal singleton between two mixed blocks. Include ordinary
    # and reversed archives with and without globally shared bytes.
    large = b"x" * ((1 << 20) + 1)
    for rows in ([b"a", b"", large, b"b", b"c"],
                 [b"a"*32 + bytes([i]) + b"b"*32 for i in range(129)],
                 [b"first", b"first", b"", b"last"] * 35):
        for reverse in (False, True):
            a = Archive(encode(rows, reverse=reverse))
            if any(a.length(i) != len(rows[i]) for i in range(-len(rows), len(rows))):
                raise AssertionError("record length")
            for i in (-len(rows)-1, len(rows)):
                try:
                    a.length(i)
                except IndexError:
                    continue
                raise AssertionError("length index accepted")


def stream_comparison(numbers):
    r = random.Random(260)
    n = len(numbers)
    texts = [f"Museum collection {i%8:02}, box {i%16:04}, sheet {i:04}".encode() for i in range(n)]
    shared = r.randbytes(1024)
    samples = {
        'text': texts,
        'shared prefix': [shared + x for x in numbers],
        'shared suffix': [x + shared for x in numbers],
        'random': [r.randbytes(128) for _ in numbers],
        'identical': [b'0' * 2048] * n,
        'duplicates': [f"#{r.randrange(10)}".encode() for _ in numbers],
    }
    print("data | raw, zlib, indexed bytes | zlib write, indexed write, indexed full, "
          "zlib batch, indexed batch, indexed single (CPU ms)")
    for name, rows in samples.items():
        width = len(rows[0])
        if any(len(row) != width for row in rows):
            raise ValueError("reference requires fixed-width records")
        stream, std_encode = timed(lambda: zlib.compress(b''.join(rows), 1))
        blob, write = timed(lambda: encode(rows))
        whole, read = timed(lambda: list(Archive(blob)))
        indices = [r.randrange(n) for _ in range(32)]

        def stream_batch():
            data = zlib.decompress(stream)
            return [data[i*width:(i+1)*width] for i in indices]

        some, access = timed(lambda: batch(blob, indices))
        reference, std_access = timed(stream_batch)
        one, single = timed(lambda: Archive(blob)[indices[0]])
        if whole != rows or some != reference or some != [rows[i] for i in indices] or one != some[0]:
            raise AssertionError(name)
        print(name, n*width, len(stream), len(blob), std_encode, write, read, std_access, access, single)


def orientation_comparison(numbers):
    r = random.Random(260)
    shared = r.randbytes(1024)
    tails = [r.randbytes(160) for _ in range(8)]
    indices = [r.randrange(len(numbers)) for _ in range(32)]
    print("data | magic, bytes, write, batch (CPU ms)")
    for case, rows in [
        ('one suffix', [x + shared for x in numbers]),
        ('eight suffixes', [x + tails[i % 8] for i, x in enumerate(numbers)]),
        ('one prefix', [shared + x for x in numbers])
    ]:
        for reverse in (False, True):
            blob, write = timed(lambda: encode(rows, reverse=reverse))
            sample, access = timed(lambda: batch(blob, indices))
            if list(Archive(blob)) != rows or sample != [rows[i] for i in indices]:
                raise AssertionError(case)
            if reverse:
                direct = encode([x[::-1] for x in rows])
                if blob[4:-4] != direct[4:-4]:
                    raise AssertionError("payload differs after independent reversal")
            print(case, blob[:4].decode(), len(blob), write, access)


if __name__ == '__main__':
    print(sys.version.split()[0], zlib.ZLIB_RUNTIME_VERSION)
    values = [i.to_bytes(4, 'big') for i in range(2048)]
    stream_comparison(values)
    orientation_comparison(values)
    check_lengths()
