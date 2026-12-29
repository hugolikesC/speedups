"""Independent coordinate and ordering checks for the canvas conversion."""

from itertools import permutations

import application as app


def reference(cell):
    # Walk the four quadrants at each level, starting at the root.
    x, y = map(int, cell.split(','))
    number = 0
    for bit in range(15, -1, -1):
        quadrant = ((x >> bit) & 1) + 2 * ((y >> bit) & 1)
        number = 4 * number + quadrant
    return number


def check_fast(items):
    expected = tuple(map(app.finish, map(app.prepare, items)))
    result = app.fast(items)
    assert type(result) is tuple and result == expected
    assert all(type(v) is int and 0 <= v <= 10**15 for v in result)
    assert all(type(v) is int for v in expected)


def check_hand_examples():
    examples = (
        ('00000,00000/000,000', '00000,00000', 0),
        ('00001,00000/255,255', '00001,00000', 1),
        ('00000,00001/002,040', '00000,00001', 2),
        ('00001,00002/007,015', '00001,00002', 9),
        ('00003,00005/012,034', '00003,00005', 39),
        ('00003,00005/200,001', '00003,00005', 39),
        ('65535,00000/001,255', '65535,00000', 1431655765),
        ('00000,65535/255,001', '00000,65535', 2863311530),
        ('65535,65535/255,255', '65535,65535', 4294967295),
    )
    for raw, cell, number in examples:
        assert app.prepare(raw) == cell
        assert app.finish(cell) == number == reference(cell)
        assert app.fast((raw,)) == (number,)
    requests = tuple(row[0] for row in examples)
    for order in permutations(requests[:5]):
        check_fast(order + requests[5:] + order)
    check_fast(())


def check_generation(seed):
    entire = app.make(seed, 8192, 8192)
    base = tuple(map(app.prepare, entire))
    for n, k in ((0, 0), (1, 1), (2, 2), (32, 1), (129, 17), (128, 128),
                 (257, 129), (517, 13), (8192, 1), (8192, 127), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and items == app.make(seed, n, k)
        assert len(items) == len(set(items)) == n
        cells = tuple(map(app.prepare, items))
        assert len(set(cells)) == k
        for i, (item, cell) in enumerate(zip(items, cells)):
            assert type(item) is str and len(item) == 19
            assert item.isascii() and item.isprintable()
            assert type(cell) is str and len(cell) == 11
            assert cell.isascii() and cell.isprintable()
            label, offset = item.split('/')
            assert cell == label == base[i % k]
            x, y = map(int, label.split(','))
            u, v = map(int, offset.split(','))
            assert 0 <= x < 65536 and 0 <= y < 65536
            assert 0 <= u < 256 and 0 <= v < 256
            assert item == f'{x:05d},{y:05d}/{u:03d},{v:03d}'
        for cell in cells[:k]:
            assert app.finish(cell) == reference(cell)
        check_fast(items)
        check_fast(items[::2] + items[1::2][::-1])
    return entire


def check_other_grids():
    for bit in range(16):
        field = f'{1 << bit:05d}'
        pair = (field + ',00000/000,000', '00000,' + field + '/000,000')
        assert app.fast(pair) == (1 << (2 * bit), 1 << (2 * bit + 1))
        check_fast(pair)
    axes = (0, 1, 2, 9, 10, 127, 128, 255, 256, 9999, 10000, 32767, 32768, 65535)
    mesh = tuple(f'{x:05d},{y:05d}/081,095' for x in axes for y in axes)
    diagonal = tuple(f'{i:05d},{65535 - i:05d}/100,150' for i in range(0, 65536, 127))
    for items in (mesh, diagonal, mesh[::-1] + diagonal + mesh):
        check_fast(items)
        assert app.fast(items) == tuple(reference(raw.split('/')[0]) for raw in items)


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and '|' not in name
    check_hand_examples()
    a = check_generation(1)
    b = check_generation(2)
    assert a != b and app.prepare(a[0]) != app.prepare(b[0])
    check_fast(a[::2] + b[::-2])
    check_fast((a[0], b[20], a[0], a[17], b[20]) * 301)
    check_fast(app.make(1, 300, 17) + app.make(2, 400, 17)[::-1] + a[:60])
    check_other_grids()
    print('All canvas grid checks passed.')


if __name__ == '__main__':
    main()
