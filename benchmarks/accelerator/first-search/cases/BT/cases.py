"""Short warehouse IDs and long handling notes in the same search."""

from random import Random


def _notice(rng, labels, size):
    lines = (b"Move tote " + label + b" to the upper rack before packing."
             for label in rng.sample(labels, 28))
    return b"\n".join(lines)[:size - 1] + b"."


def cases(seed):
    rng = Random(seed)
    labels = [f"B{i:02X}".encode("ascii") for i in range(256)]
    tags = [bytes((i,)) for i in range(256)]
    rng.shuffle(labels)
    rng.shuffle(tags)

    # Duplicate notes and IDs around output word boundaries, plus a late mismatch.
    counts = (63, 64, 65, 127, 128, 129, 191, 192, 193, 255, 256)
    sizes = (511, 512, 513, 767, 768, 769, 1022, 1023, 1024, 1023, 1024)
    for count, size in zip(counts, sizes):
        note = _notice(rng, labels, size)
        words = labels[:count]
        words[0] = words[-1] = note
        words[min(63, count - 2)] = note[:-1] + b"!"
        words[1] = words[2]
        files = (note + labels[2], b"", labels[2] + b"\n" + note,
                 note[:-1], b",".join(labels[::16]))
        yield files, tuple(words)

    # Binary tag lists split between files, with one intact altered copy.
    marks = tuple(b"\x00" + tag for tag in tags[:127])
    packet = (b"\xff\n".join(marks) * 3)[:1024]
    for cut in (1, 2, 63, 64, 511, 512, 1023):
        variant = packet[:cut] + bytes((packet[cut] ^ 1,)) + packet[cut + 1:]
        words = marks[:63] + (packet, variant) + marks[63:]
        yield (packet[:cut], packet[cut:], b"", variant), words

    # Repeated labels on a tape. Long matches overlap every four bytes.
    for i, size in enumerate((255, 511, 512, 513, 1023, 1024)):
        tape = (labels[i] + b"|") * 2050
        note = tape[:size]
        pos = (0, size // 2, size - 1)[i % 3]
        near = note[:pos] + b"\x00" + note[pos + 1:]
        words = tags.copy()
        words[64] = note
        words[192] = near
        words[255] = words[0]
        run = tape if size == 1024 else tape[:3 * size]
        yield (run, note[:-1], near), tuple(words)

    # Adjacent notes at odd offsets, queried with nested prefixes and suffixes.
    for offset in (1, 63, 127):
        first = _notice(rng, labels, 1024)
        second = _notice(rng, labels, 1024)
        middle = first[1:-1]
        words = labels[:252] + [first, second, first[:-1], middle]
        rng.shuffle(words)
        files = (b" " * offset + first + second, second + first[1:],
                 first[:-1] + b"!", b"|".join(labels))
        yield files, tuple(words)

    # No files, all empty files, and a note divided among all 64 files.
    note = _notice(rng, labels, 1024)
    words = tuple(labels[:63]) + (note, note) + tuple(labels[63:126])
    yield (), words
    yield (b"",) * 64, words
    yield tuple(note[k:k + 16] for k in range(0, 1024, 16)), words

    # Only the last file has the full note. Repeat it at both ends of the word list.
    files = tuple(labels[i] + note[:i] for i in range(63)) + (note,)
    yield files, (note,) + tuple(labels[:254]) + (note,)
