"""Independent wire, replay and edge checks for log_controls.py."""

from itertools import product
from random import Random
import zlib

if __package__:
    from .log_controls import (
        FlatLog, aligned_pack, aligned_unpack, flat_patch, sync_pack, sync_unpack,
    )
else:
    from log_controls import (
        FlatLog, aligned_pack, aligned_unpack, flat_patch, sync_pack, sync_unpack,
    )


def _reject(action):
    try:
        action()
    except (ValueError, zlib.error):
        return
    raise AssertionError("Expected malformed input to be rejected")


def _flat():
    choices = (b'{"x":1}\n', '{"x":"🎁"}\n'.encode())
    logs = [rows for n in range(5) for rows in product(choices, repeat=n)]
    receiver = FlatLog()
    for before in logs:
        for after in logs:
            # Use value-equal but independently allocated records.
            copy = tuple(bytes(bytearray(row)) for row in after)
            keep = 0
            for old, new in zip(before, copy):
                if old != new:
                    break
                keep += 1
            wire = flat_patch(before, copy)
            assert wire == keep.to_bytes(8, "big") + b"".join(copy[keep:])
            receiver = FlatLog(b"".join(before))
            receiver.apply(wire)
            assert receiver.dump() == b"".join(copy)
            assert receiver.byte_size == sum(map(len, copy))
            assert len(receiver) == len(copy)

    receiver = FlatLog()
    before = ()
    rng = Random(7)
    # Exercise many partial truncations and regrowth on a single receiver.
    for i in range(128):
        tail = tuple(('{"i":%d}\n' % j).encode() for j in range(i, i + i % 5))
        if i % 3 == 0:
            receiver.append(b"".join(tail))
            before += tail
        else:
            after = before[:rng.randint(0, len(before))] + tail
            receiver.apply(flat_patch(before, after))
            before = after
        assert receiver.dump() == b"".join(before)
        assert len(receiver) == len(before)
    snapshot = receiver.dump()
    for bad in (b"", b"\x00" * 7, b"\xff" * 8, b"\x00" * 8 + b"missing LF"):
        _reject(lambda: receiver.apply(bad))
        assert receiver.dump() == snapshot
    _reject(lambda: receiver.append(b"missing LF"))
    _reject(lambda: FlatLog(b"missing LF"))
    assert receiver.dump() == snapshot


def _sync():
    rng = Random(7)
    for chunks in ([], [b""], [b"", b"", b""], [b"row\n"], [
            b"{}\n", b"", b"repeat\n" * 8192, b"repeated\n" * 4096,
            rng.randbytes(40000), "木の匙\n".encode(), b""]):
        frames = list(sync_pack(chunks))
        assert len(frames) == len(chunks)
        assert list(sync_unpack(frames)) == chunks
        if not frames:
            continue
        assert zlib.decompress(b"".join(frames)) == b"".join(chunks)
        decoder = zlib.decompressobj()
        for frame, chunk in zip(frames, chunks):
            assert decoder.decompress(frame) == chunk
        assert decoder.eof and not decoder.unused_data
        _reject(lambda: list(sync_unpack(frames[:-1] + [frames[-1][:-1]])))
        _reject(lambda: list(sync_unpack(frames + [b"extra"])))
        _reject(lambda: list(sync_unpack(frames[:-1] + [frames[-1] + b"extra"])))


def _aligned():
    block = 16 * 1024
    noise = Random(11).randbytes(2 * block + 1)
    for base in (b"", b"sample", noise[:block], noise):
        for size in (0, 1, block - 1, block, block + 1, 2 * block, 2 * block + 1):
            target = noise[:size]
            patch = aligned_pack(base, target)
            assert aligned_unpack(base, patch) == target
            pos = 0
            for offset in range(0, size, block):
                n = int.from_bytes(patch[pos:pos + 4], "big")
                pos += 4
                decoder = zlib.decompressobj(zdict=base[offset:offset + block])
                output = decoder.decompress(patch[pos:pos + n]) + decoder.flush()
                assert decoder.eof and not decoder.unused_data
                assert output == target[offset:offset + block]
                pos += n
            assert pos == len(patch)
            if patch:
                _reject(lambda: aligned_unpack(base, patch[:-1]))
                _reject(lambda: aligned_unpack(base, patch + b"?"))

    def frame(data):
        return len(data).to_bytes(4, "big") + data

    short = frame(zlib.compress(b"short"))
    for bad in (b"x", b"\x00" * 4, b"\xff" * 4, short + short,
                frame(zlib.compress(b"")), frame(zlib.compress(noise)),
                frame(zlib.compress(b"x") + b"trailing")):
        _reject(lambda: aligned_unpack(b"", bad))


def run():
    _flat()
    _sync()
    _aligned()


if __name__ == "__main__":
    run()
    print("Stateful log controls passed.")
