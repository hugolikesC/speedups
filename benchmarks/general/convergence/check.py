"""Deterministic differential checks. This file does not open any author submissions."""
from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kernels as k
import native


def need(truth):
    if not truth:
        raise AssertionError("check failed")


def reject(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError("missing rejection")


def verify(c, table, histories, expected=None):
    token = c.validate(table, histories)
    if expected is None:
        expected = k.reference(table, histories)
    outputs = [fn(table, histories) for fn in (k.forward, k.translated)]
    outputs.extend(fn(token) for fn in (c.direct, c.reset, c.converge))
    stats = k.counts(c, token, table, histories, expected)
    for got in outputs:
        k.verify(got, expected)
    return stats["Converge"]


def invalid(c):
    rows = (bytes([0, 1]), bytes([1, 1]))
    jobs = ((0, b"\0\1"),)
    for x in (list(rows), (bytearray(1),), (b"\0", "x"), (memoryview(b"\0"),)):
        reject(TypeError, c.validate, x, jobs)
    for x in ((), (b"",), (bytes(257),), (b"\0",) * 257, (b"\0", b"\0\0"),
              (bytes([2, 1]), bytes(2))):
        reject(ValueError, c.validate, x, jobs)

    class Int(int):
        pass

    class Buf(bytes):
        pass

    class Pair(tuple):
        pass

    for x in ([jobs], ([0, b""],), ((0, bytearray()),), ((True, b""),), ((Int(0), b""),),
              ((0, Buf()),), (Pair((0, b"")),), Pair(jobs)):
        reject(TypeError, c.validate, rows, x)
    for x in (((0,),), ((-1, b""),), ((2, b""),), ((1 << 4096, b""),),
              ((0, b"\x02" + b"\1"*64),), ((0, bytes(65537)),), jobs * 129,
              ((0, bytes(65536)),) * 4 + jobs):
        reject(ValueError, c.validate, rows, x)
    for fn in (c.direct, c.reset, c.converge):
        reject(TypeError, fn, (rows, jobs))
    token = c.validate(rows, jobs)
    reject(TypeError, type(token))
    reject(ValueError, c.account, token, 3)
    reject(ValueError, k.verify, (True,), (1,))
    reject(ValueError, k.verify, [1], (1,))
    reject(ValueError, k.verify, (1, 0), (0, 1))
    # A token holds exactly one reference to each original tuple and never a mutable view.
    table = tuple(bytes(range(8)) for _ in range(5))
    histories = tuple((i % 8, bytes(range(5))) for i in range(19))
    before = sys.getrefcount(table), sys.getrefcount(histories)
    token = c.validate(table, histories)
    saved = c.converge(token)
    need((sys.getrefcount(table), sys.getrefcount(histories)) == tuple(x+1 for x in before))
    del token
    need(before == (sys.getrefcount(table), sys.getrefcount(histories)))
    need(saved == tuple(i % 8 for i in range(19)))


def exhaustive(c):
    # All binary two-state tables and all short words from both initial states.
    words = [bytes(w) for n in range(7) for w in product(range(2), repeat=n)]
    batches = [tuple((x, p) for p in words) for x in range(2)]
    functions = tuple(bytes(w) for w in product(range(2), repeat=2))
    for rows in product(functions, repeat=2):
        for batch in batches:
            verify(c, rows, batch)
            verify(c, rows, tuple((x, b"\1\0"*16 + p*4) for x, p in batch))
    # All pairs of arbitrary three-state maps on several probe-length tails.
    functions = tuple(bytes(w) for w in product(range(3), repeat=3))
    jobs = tuple((s, block * 40) for block in (b"\0", b"\1", b"\1\0\0") for s in range(3))
    for rows in product(functions, repeat=2):
        verify(c, rows, jobs)


def adversarial(c):
    verify(c, (b"\0",), (), ())
    verify(c, (b"\0",), ((0, b""), (0, bytes(1))), (0, 0))
    # Endpoints agree yet the middle state survives. Full-map certification is essential.
    jobs = ((1, bytes(256)),) * 10
    stats = verify(c, (bytes([0, 1, 0]),), jobs, (1,) * 10)
    need(stats["map_hits"] == 0 and stats["layers"] > 0 and stats["pauses"] == 6)
    stats = verify(c, (bytes([1, 2, 2, 1]),), ((0, bytes(512)),), (2,))
    need(stats["map_hits"] == 1)
    rows = (bytes([1, 2, 3, 3]), bytes([3, 2, 1, 0]))
    stats = verify(c, rows, ((3, bytes(256) + b"\1"),), (0,))
    need(stats["mono_hits"] == 1)
    # A late regime change during a pause can forgo savings, never the answer.
    mixed = ((2, b"\1"*128),)*2 + ((0, bytes(128)),)*7
    stats = verify(c, rows, mixed, (2, 2) + (3,)*7)
    need(stats["pauses"] == 6 and stats["mono_hits"] == 1)

    ident = bytes(range(256))
    rows = (ident,)*255 + (b"\xff"*256,)
    for n in (1, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127):
        # Every possible last-reset position, including those around 8-byte boundaries.
        jobs = ((1, bytes(n)),) + tuple((0, bytes(i) + b"\xff" + bytes(n-i-1)) for i in range(n))
        verify(c, rows, jobs, (1,) + (255,)*n)
    verify(c, rows, ((255, bytes(65536)),) * 4, (255,)*4)
    verify(c, (bytes(256), ident, bytes([173])*256), ((1, b"\0\2\1"*151),), (173,))
    verify(c, (ident, ident[::-1]), tuple((x, b"\1"*63) for x in range(128)),
           tuple(255-x for x in range(128)))


def random_tables(c):
    rng = Random(719283)
    lengths = (0, 7, 31, 32, 33, 64, 129, 511, 513, 1024, 4097)
    for s in (1, 2, 3, 8, 15, 16, 17, 31, 64, 127, 255, 256):
        for a in (1, 5, 16, 256):
            raw = tuple(bytes(rng.randrange(s) for _ in range(s)) for _ in range(a))
            events = tuple((rng.randrange(s), bytes(rng.randrange(a) for _ in range(n)))
                           for n in lengths)
            verify(c, raw, events)
            ordered = tuple(bytes(sorted(r, reverse=i%2 == 1)) for i, r in enumerate(raw))
            verify(c, ordered, events)


def exercise(c):
    invalid(c)
    exhaustive(c)
    adversarial(c)
    random_tables(c)


if __name__ == "__main__":
    with native.compiled() as module:
        exercise(module)
    print("Validation, exhaustive, adversarial and randomized state checks passed.")
