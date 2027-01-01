"""Search batches that turn repetitive after some earlier partial matches."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Term count, term length, position of the busy file, and its alphabet.
    layouts = (
        (32, 16, 1, b"ab"),
        (63, 1024, 2, b"\x00\xff"),
        (64, 32, 3, b"XY"),
        (65, 127, 1, b"\r\n"),
        (128, 19, 63, b"\x80\x81"),
        (193, 64, 64, b"01"),
        (511, 48, 6, b"*?"),
        (640, 100, 187, b"\xfe\x00"),
    )
    for i, (count, length, slot, alphabet) in enumerate(layouts):
        table = bytes.maketrans(b"01", alphabet)
        # Each cycle contains all four adjacent pairs, but never four
        # consecutive zeros. Put the distinguishing run early or late.
        cycle = (b"0011", b"001011", b"110001")[i % 3].translate(table)
        pad = (cycle * length)[:length - 14]
        words = []
        for number in rng.sample(range(1024), count):
            code = (b"0000" + format(number, "010b").encode()).translate(table)
            words.append(pad + code if i % 2 else code + pad)

        tag = b"parcel/%06d" % rng.randrange(1000000)
        old, new = b"hold/" + tag, b"send/" + tag
        shared, late, tail = words[8:11]
        words[11] = b"archive/" + old
        words[:6] = [old, new, tag, tag[2:], shared[1:], b"<>"]
        if i % 3 == 1:
            words[6:8] = [alphabet[:1], alphabet[1:]]
        # Two batches exercise restoration of over 64 different labels.
        labels = []
        if i >= 6:
            labels = [b"bay-%03d" % j for j in rng.sample(range(1000), 144)]
            words[16:160] = labels

        # Put duplicates on either side of output word boundaries.
        for j in range(63, count, 64):
            words[j] = shared
            if j + 1 < count:
                words[j + 1] = old

        # Start with nested text matches. In some batches also match one
        # member of the group that uses only the four frequent pairs.
        files = [words[11]] + [b""] * (slot - 1)
        if i in (1, 4, 7):
            files[0] += (b"\nfiled " + old) * 640
        if labels:
            files[1] = b"|".join(reversed(labels))
        if slot > 1:
            files[-1] = tag + (b"|" + shared if i in (2, 4, 5) else b"")
        files[-1] += b"<"

        # The split delimiter tests file isolation. Place an earlier match
        # on one side of the dense stretch and a new match at its far end.
        prefix = (old, shared, tag, b"")[i % 4]
        suffix = (shared, new, old, new)[i % 4]
        prefix += b"|" + b"|".join(labels[::3])
        suffix += b"|" + b"|".join(labels[1::3])
        lead = b"checked\n" * (512 * (i % 3))
        dense = cycle * (5300 + 350 * i)
        files.append(b">" + prefix + b"|" + lead + dense + b"|" + suffix + b"|" + late)
        if i:
            # Check a fresh row, an unrelated hit, and the original state.
            following = dense[:4096] if i % 2 else b""
            files.extend((following, tail, new + b"|" + shared, files[0]))
        yield tuple(files), tuple(words)
