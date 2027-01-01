"""Exact cubic scanner correction from the grid centre and spread.

For aligned endpoints and nonzero steps, a fixed number of integer
operations suffices at every generated size. Integer precision grows
with the coordinates and the number of samples.
"""


def total(x0, x_stop, dx, y0, y_stop, dy, xxy, xyy):
    # Each generated stop is exactly one step past the last sample.
    # Dividing the signed spans by the signed steps works in either direction.
    span_x = x_stop - x0
    span_y = y_stop - y0
    width = span_x // dx
    height = span_y // dy
    if not width or not height:
        return 0

    # First plus last is twice the mean coordinate.
    mx = x0 + x_stop - dx
    my = y0 + y_stop - dy

    # For k from 0 through w-1, the mean of (2*k - (w-1))**2 is
    # (w**2 - 1)/3. Thus twelve times the variance on a regularly
    # spaced axis is (w*step)**2 - step**2. Add twelve times the
    # squared mean to obtain twelve times the mean square.
    qx = 3 * mx * mx + span_x * span_x - dx * dx
    qy = 3 * my * my + span_y * span_y - dy * dy

    # Every x pairs with every y. The product of the scaled means
    # carries a factor of 24, removed only after counting all points.
    scaled = xxy * qx * my + xyy * mx * qy
    return width * height * scaled // 24
