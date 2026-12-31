"""Check expression bounds and an independent byte budget."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect_tree(tree, columns):
    if type(tree) is int:
        assert abs(tree) <= 1_000_000
        return 1, 1, 1
    assert type(tree) is tuple and len(tree) == 3
    op, x, y = tree
    assert type(op) is str and op in ("+", "-", "*", "col")
    if op == "col":
        assert type(x) is int and 0 <= x < 4
        assert type(y) is int and 0 <= y < 4
        columns.add((x, y))
        return 1, 1, 1
    left, ld, lt = inspect_tree(x, columns)
    right, rd, rt = inspect_tree(y, columns)
    return 1 + left + right, 1 + max(ld, rd), lt * rt if op == "*" else lt + rt


def evaluate(tree, rows):
    if type(tree) is int:
        return tree
    op, x, y = tree
    if op == "col":
        return rows[x][y]
    left, right = evaluate(x, rows), evaluate(y, rows)
    if op == "*":
        return left * right
    if op == "+":
        return left + right
    return left - right


def byte_budget(take, camera, sound, archive):
    duration, before, after, cameras = take
    width, height, fps, bytes_per_pixel = camera
    rate, channels, sample_bytes, sound_header = sound
    frame_header, clip_header, manifest, copies = archive
    fixed = cameras * clip_header + manifest + sound_header
    images_per_second = fps * cameras
    pixels = images_per_second * width * height
    video_rate = pixels * bytes_per_pixel + images_per_second * frame_header
    sound_rate = channels * sample_bytes * rate
    per_second = video_rate + sound_rate
    return copies * (fixed + before * per_second + duration * per_second + after * per_second)


def validate(seed, n):
    case = generate(seed, n)
    assert case == generate(seed, n)
    assert type(case) is tuple and len(case) == 2
    tables, expr = case
    assert type(tables) is tuple and len(tables) == 4
    for table, scale in zip(tables, (1, 3, 6, 12)):
        assert type(table) is tuple and len(table) == (n + scale - 1) // scale
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 1 <= x <= 1_000_000 for x in row)
    columns = set()
    nodes, depth, terms = inspect_tree(expr, columns)
    assert columns == set(product(range(4), repeat=2))
    assert nodes <= 127 and depth <= 32 and terms == 12
    return tables, expr


def check():
    for seed in (0, 5, 97):
        for n in (1, 4, 13):
            tables, expr = validate(seed, n)
            for rows in product(*tables):
                assert evaluate(expr, rows) == byte_budget(*rows)

    large, expr = validate(23, 8192)
    # A one-second shot with two cameras, one audio file and two copies.
    example = ((1, 0, 0, 2), (1920, 1080, 24, 3), (48000, 2, 3, 44), (64, 4096, 2048, 2))
    assert evaluate(expr, example) == byte_budget(*example) == 597_799_512
    assert all(len(set(table)) > 1 for table in large)
    assert all(w <= 4096 or fps <= 30 for w, _, fps, _ in large[1])
    assert all((channels == 2) == (header == 44) for _, channels, _, header in large[2])
    print("Structure, byte budgets and full-size generation passed.")


if __name__ == "__main__":
    check()
