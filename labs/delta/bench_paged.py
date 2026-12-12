"""Benchmark fixed-size snapshots with known writes and independent controls.

All controls use the same four ordered, 16-byte, page-local updates per
revision. The specialized controls assume fixed record width, offset size
and ordering. The production paged module accepts arbitrary valid writes.
"""

from hashlib import sha256
from random import Random
from struct import Struct

if __package__:
    from . import paged
else:
    import paged


_EDIT = Struct(">I16s")
_PAGE = 4096


def _check(ok):
    if not ok:
        raise AssertionError("Fixed-size snapshot mismatch")


def _edit(data, writes):
    # Edit one immutable byte string with a single native join.
    view = memoryview(data)
    parts = []
    pos = 0
    for offset, new in writes:
        parts.extend((view[pos:offset], new))
        pos = offset + len(new)
    parts.append(view[pos:])
    return b"".join(parts)


def _index(data):
    pages = tuple(data[i:i+_PAGE] for i in range(0, len(data), _PAGE))
    hashes = tuple(sha256(p).digest() for p in pages)
    return pages, hashes, sha256(b"".join(hashes)).digest()


def _rewrite_index(state, writes):
    pages, hashes = list(state[0]), list(state[1])
    for offset, new in writes:
        i, j = divmod(offset, _PAGE)
        page = pages[i]
        pages[i] = page[:j] + new + page[j+len(new):]
        hashes[i] = sha256(pages[i]).digest()
    return tuple(pages), tuple(hashes), sha256(b"".join(hashes)).digest()


def run(seed, updates, rounds, timed, size=1 << 20):
    rng = Random(seed)
    data = rng.randbytes(size)
    commands = []
    # 16-byte alignment means the specialized baseline never needs a
    # cross-page write. Each changed byte differs from the previous value.
    state = bytearray(data)
    for _ in range(updates):
        batch = []
        for quarter in range(4):
            i = 16 * (quarter * (size // 64) + rng.randrange(size // 64))
            chunk = bytes(x ^ rng.randint(1, 255) for x in state[i:i+16])
            state[i:i+16] = chunk
            batch.append((i, chunk))
        commands.append(batch)
    del state
    initial = paged.Snapshot.from_bytes(data)
    checksum = sha256(data).digest()
    table = _index(data)

    def flat(mode, source=None, verify=False):
        doc, digest = data, checksum
        index = table
        if mode == "index":
            digest = table[2]
        result = []
        for entry in commands if source is None else source:
            if source is None:
                batch = entry
                frame = b"".join(_EDIT.pack(i, v) for i, v in batch)
            else:
                frame = entry if mode == "raw" else entry[64:]
                batch = _EDIT.iter_unpack(frame)
            old = digest
            if mode == "index":
                index = _rewrite_index(index, batch)
                digest = index[2]
            else:
                doc = _edit(doc, batch)
                if mode == "hash":
                    digest = sha256(doc).digest()
            if source is None:
                result.append(frame if mode == "raw" else old + digest + frame)
            elif mode != "raw":
                _check(entry[:32] == old and entry[32:64] == digest)
            if verify:
                yield b"".join(index[0]) if mode == "index" else doc
        if not verify:
            yield result

    def send():
        cursor = initial
        frames = []
        for writes in commands:
            cursor, p = cursor.transact(writes)
            frames.append(p)
        return frames

    def receive(frames, dump=False):
        cursor = initial
        size = 0
        for patch in frames:
            cursor = paged.restore(cursor, patch)
            size += len(cursor.dump()) if dump else len(cursor)
        return size

    frames = send()
    # Compare every transition byte for byte without retaining all flat copies.
    results = []
    for label, mode in (("known writes", "raw"), ("whole SHA-256", "hash"),
                        ("flat page index", "index")):
        control = next(flat(mode))
        cursor = initial
        count = 0
        for i, other in enumerate(flat(mode, control, True)):
            cursor = paged.restore(cursor, frames[i])
            _check(cursor.dump() == other)
            count += 1
        _check(count == updates)
        results.append(dict(method=label, bytes=sum(map(len, control)),
                            encode_ms=timed(lambda: next(flat(mode)), rounds),
                            restore_ms=timed(lambda: next(flat(mode, control)), rounds)))
    results.append(dict(method="paged tree", bytes=sum(map(len, frames)),
                        encode_ms=timed(send, rounds),
                        restore_ms=timed(lambda: receive(frames), rounds)))
    setup = dict(whole_initial_hash_ms=timed(lambda: sha256(data).digest(), rounds),
                 flat_initial_index_ms=timed(lambda: _index(data), rounds),
                 tree_initial_index_ms=timed(lambda: paged.Snapshot.from_bytes(data), rounds),
                 tree_restore_and_dump_ms=timed(lambda: receive(frames, True), rounds))
    return dict(workload="fixed binary / known writes", count=updates,
                raw_bytes=size * updates, bytes_per_snapshot=size, setup=setup,
                results=results)
