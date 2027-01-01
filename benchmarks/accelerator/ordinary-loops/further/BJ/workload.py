"""Estimate yarn stock for one woven sample of every size that fits a frame.

Each column uses one blue vertical strand and each row one rust horizontal
strand. Cell dimensions and the combined tails at both ends are in millimetres.
Yarn densities are in micrograms per millimetre, so the total is in micrograms.
This estimate treats the strands as straight and ignores stretch.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    column_mm = rng.randint(2, 6)
    row_mm = rng.randint(2, 6)
    blue_tail = 2 * rng.randint(25, 70)
    rust_tail = 2 * rng.randint(20, 60)
    blue_density = rng.randint(180, 620)
    rust_density = rng.randint(200, 680)
    frame_width = max(column_mm, n * column_mm * rng.randint(62, 90) // 100)
    frame_height = max(row_mm, h * row_mm * rng.randint(62, 90) // 100)
    return (n, h, column_mm, row_mm, frame_width, frame_height,
            blue_tail, rust_tail, blue_density, rust_density)


def total(widths, heights, column_mm, row_mm, frame_width, frame_height,
          blue_tail, rust_tail, blue_density, rust_density):
    mass = 0
    for last_column in range(widths):
        for last_row in range(heights):
            width = (last_column + 1) * column_mm
            height = (last_row + 1) * row_mm
            if width <= frame_width and height <= frame_height:
                mass += ((last_column + 1) * (height + blue_tail) * blue_density
                         + (last_row + 1) * (width + rust_tail) * rust_density)
    return mass


def check(widths, heights, column_mm, row_mm, frame_width, frame_height,
          blue_tail, rust_tail, blue_density, rust_density):
    # Count whole strands and crossings separately across the size catalogue.
    columns = min(widths, frame_width // column_mm)
    rows = min(heights, frame_height // row_mm)
    column_sum = columns * (columns + 1) // 2
    row_sum = rows * (rows + 1) // 2
    crossings = column_sum * row_sum
    blue_mm = crossings * row_mm + column_sum * rows * blue_tail
    rust_mm = crossings * column_mm + row_sum * columns * rust_tail
    return blue_mm * blue_density + rust_mm * rust_density
