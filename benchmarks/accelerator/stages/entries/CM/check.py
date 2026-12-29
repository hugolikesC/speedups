"""Check both paths against the page pairs printed on each physical sheet."""

import application


AREA = 512 * 768


def sheet_label(pixel):
    section, within = divmod(pixel, 16 * AREA)
    folio = within // AREA + 1
    for sheet in range(1, 5):
        first = sheet * 2 - 1
        last = 17 - first
        for side, left, right in (("front", last, first), ("back", first + 1, last - 1)):
            if folio == left or folio == right:
                half = "left" if folio == left else "right"
                return f"Section {section + 1}, sheet {sheet}, {side} {half}"
    raise AssertionError("page missing from all four sheets")


def check_values(values):
    assert type(values) is tuple
    assert all(type(x) is str and 1 <= len(x) <= 120 and x.isascii() and x.isprintable()
               for x in values)


def check_batch(items):
    pages = tuple(map(application.prepare, items))
    assert all(type(x) is int and 0 <= x <= 10**15 for x in pages)
    assert all(page == pixel // AREA for page, pixel in zip(pages, items))
    direct = tuple(map(application.finish, pages))
    fast = application.fast(items)
    check_values(direct)
    check_values(fast)
    assert fast == direct == tuple(map(sheet_label, items))
    return pages


def examples():
    marks = (0, 393_215, 393_216, 2_752_529, 3_145_728, 6_291_455, 6_291_456)
    pages = (0, 0, 1, 7, 8, 15, 16)
    expected = (
        "Section 1, sheet 1, front right",
        "Section 1, sheet 1, front right",
        "Section 1, sheet 1, back left",
        "Section 1, sheet 4, back left",
        "Section 1, sheet 4, back right",
        "Section 1, sheet 1, front left",
        "Section 2, sheet 1, front right",
    )
    assert tuple(map(application.prepare, marks)) == pages
    assert tuple(map(application.finish, pages)) == expected
    assert application.fast(marks) == expected
    check_batch(())
    check_batch(marks[::-1] * 3)
    check_batch(tuple(p * AREA + offset for p in range(48) for offset in (0, AREA - 1)))
    check_batch((10**15, 0, 10**15 - AREA, 10**15, 63 * AREA, AREA - 1))
    # Exercise repeated placements across widely separated sections.
    sparse = tuple((16 * 7919 * i + i % 16) * AREA + i for i in range(257))
    check_batch(sparse + sparse[::-1])


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    reference = tuple(map(application.prepare, pool))
    for n in range(1, 34):
        for k in range(1, n + 1):
            sample = application.make(seed, n, k)
            assert len(set(sample)) == n
            assert tuple(map(application.prepare, sample)) == tuple(reference[i % k] for i in range(n))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (51, 16), (319, 23),
                 (8192, 1), (8192, 127), (8192, 4097), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        pages = check_batch(items)
        assert len(set(pages)) == k
        assert pages == tuple(reference[i % k] for i in range(n))
        check_batch(items[1::2] + items[::2])
        check_batch(items[::-1])
    return pool


def main():
    description = application.label()
    assert type(description) is str and 1 <= len(description) <= 60
    assert description.isascii() and description.isprintable() and "|" not in description
    examples()
    first = generated(1)
    second = generated(2)
    assert first != second
    combined = first[::3] + second[::-4] + first[:35] * 9
    check_batch(combined)
    check_batch(combined[::-1])
    check_batch((second[7], first[8], first[7], second[7]) * 301)
    print("PASS folded sheet pairs, page boundaries, distinct inputs, residue counts and mixed batches")


if __name__ == "__main__":
    main()
