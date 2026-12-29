"""Check generated tickets, independent label parsing and both batch paths."""

import application


def text(value):
    return type(value) is str and 1 <= len(value) <= 120 and value.isascii() and value.isprintable()


def reference(specification):
    name, sizes = specification.split(":")
    dimensions, count = sizes.split("@")
    width, length = dimensions.split("*")
    words = " ".join(word.capitalize() for word in name.split("_"))
    return f"{words} - {int(width)} x {int(length)} mm - pack of {int(count)}"


def compare(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    result = application.fast(items)
    assert type(result) is tuple and all(map(text, result))
    assert result == direct
    return result


def hand_check():
    tickets = (
        b"ABCDEFG-XYZ/ivory_mat_board:300*900@12",
        b"ABCDEFG-AAA/blue_poster_card:50*1250@4",
        b"ZZZZZZZ-XYZ/ivory_mat_board:300*900@12",
        b"AAAAAAA-BBB/slate_mount_board:685*1385@25",
    )
    first = "Ivory Mat Board - 300 x 900 mm - pack of 12"
    expected = (first, "Blue Poster Card - 50 x 1250 mm - pack of 4",
                first, "Slate Mount Board - 685 x 1385 mm - pack of 25")
    assert application.prepare(tickets[0]) == "ivory_mat_board:300*900@12"
    assert application.finish("ivory_mat_board:300*900@12") == first
    assert compare(tickets) == expected
    assert compare(tickets * 19) == expected * 19
    # Equal samples and unchanged length cannot certify the hidden label.
    changed = tickets[0].replace(b"300", b"305")
    edges = (tickets[0],) * 150
    assert compare(edges + (changed,) + edges)[150] == (
        "Ivory Mat Board - 305 x 900 mm - pack of 12"
    )
    assert compare(()) == ()


def generated(seed):
    basis = None
    for n, k in ((8192, 8192), (8192, 127), (129, 17), (201, 64),
                 (76, 75), (32, 1), (1, 1), (0, 0)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == n
        assert rows == application.make(seed, n, k)
        assert all(type(row) is bytes and 1 <= len(row) <= 120 for row in rows)
        assert len(set(rows)) == n
        specs = tuple(map(application.prepare, rows))
        assert all(map(text, specs)) and len(set(specs)) == k
        if basis is None:
            basis = specs
        for i, (row, spec) in enumerate(zip(rows, specs)):
            assert all(32 <= c <= 126 for c in row)
            routing, body = row.split(b"/")
            run, slot = routing.split(b"-")
            assert len(run) == 7 and len(slot) == 3
            assert all(65 <= c <= 90 for c in run + slot)
            assert body.decode("ascii") == spec == basis[i % k]
        result = compare(rows)
        assert result == tuple(map(reference, specs))
        assert compare(rows[1::2] + rows[::2]) == result[1::2] + result[::2]
    return basis


def main():
    name = application.label()
    assert text(name) and len(name) <= 60 and "|" not in name
    hand_check()
    assert generated(1) != generated(2)
    a = application.make(1, 237, 7)
    b = application.make(2, 237, 223)
    mixed = tuple(x for pair in zip(a, b[::-1]) for x in pair)
    compare(mixed + a + mixed)
    compare(b + a * 3 + b)
    compare((a[0],) * 250)
    print("Ticket generation, grouping, label text and batch order passed.")


if __name__ == "__main__":
    main()
