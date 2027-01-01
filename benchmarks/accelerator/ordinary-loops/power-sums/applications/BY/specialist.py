"""Sum fourth powers of focus errors from the grid midpoint.

For k equally spaced indices i, let r = 2*i - (k-1). Reflection cancels
odd powers. Expanding the squares and fourth powers and summing from 0
to k-1 gives mean(r**2) = (k**2-1)/3 and
mean(r**4) = (k**2-1)*(3*k**2-7)/15. The number of integer operations
is fixed even when the grid contains trillions of samples.
"""


def total(left, right, pitch, bottom, top, nx, ny, focus):
    # The generated right endpoint is exactly one pitch past the last column.
    width = (right - left) // pitch
    height = top - bottom
    if not width or not height:
        return 0

    # Double the distance so even-sized grids also have integral offsets.
    # The doubled value is center + nx*pitch*r_x + ny*r_y.
    center = nx * (left + right - pitch) + ny * (bottom + top - 1) - 2 * focus
    c2 = center * center
    dx2 = (nx * pitch) ** 2
    dy2 = ny ** 2
    x = dx2 * (width * width - 1)
    y = dy2 * (height * height - 1)

    # x and y are three times the respective mean squared offsets.
    # Scale the fourth moment by 15. The mixed term contributes
    # 15 * 6 * (x/3) * (y/3) = 10*x*y by independence of the axes.
    moment = (15 * c2 * (c2 + 2 * (x + y))
              + x * (3 * x - 4 * dx2)
              + y * (3 * y - 4 * dy2)
              + 10 * x * y)
    # Remove the moment scale and the fourth power of the doubling factor.
    return width * height * moment // 240
