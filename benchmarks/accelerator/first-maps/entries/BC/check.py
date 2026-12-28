"""Independent checks for the 36-cell lighting cue converter."""

import application


def verify(items):
    expected = tuple(bin(mask).count("1") for mask in items)
    single = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple
    assert all(type(x) is int for x in single)
    assert all(type(x) is int for x in batch)
    assert expected == single == batch


def generated(seed):
    full = application.unique(seed, 8192)
    for n in (0, 1, 7, 101, 8192):
        cues = application.unique(seed, n)
        assert type(cues) is tuple and len(cues) == len(set(cues)) == n
        assert cues == full[:n] == application.unique(seed, n)
        assert all(type(x) is int and 0 <= x < 1 << 36 for x in cues)
        verify(cues)
    for a, b in zip(full, full[1:]):
        changed = a ^ b
        assert changed and (changed & (changed - 1)) == 0
    return full


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    examples = (0, 1 << 35, 0b111111, (1 << 35) | 5, (1 << 36) - 1)
    expected = (0, 1, 6, 3, 36)
    assert application.fast(examples) == expected
    assert tuple(map(application.convert, examples)) == expected
    verify(examples)
    first, second = generated(1), generated(2)
    assert first != second
    verify(first[::-1])
    verify(second[1::2] + second[::2])
    verify((first[13],) * 37)
    mixed = first[:9] + second[32:49] + first[:9]
    verify(mixed + mixed[::-1])
    verify(())
    print("Cue generation, hand answers, order, repeats and mixed batches passed")


if __name__ == "__main__":
    main()
