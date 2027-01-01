"""Sum the roller penalties from four corners of the settings grid.

For pitch p, expanding the polynomial F below gives
    F(t+p) - 2 F(t) + F(t-p) = 180 p**2 t**8.
Write the left side as G(t+p) - G(t), with G(t) = F(t) - F(t-p).
Each right step adds p to the error, so summing over right settings
leaves two G values. Each left step subtracts p, so the remaining sums
telescope to four F values. Divide once after taking their signed sum.
"""


def total(left_start, left_stop, right_start, right_stop, pitch, lead, fee, weight):
    # Fewer than 3,200,000 settings per axis keep both lengths in bounds.
    width = len(range(left_start, left_stop, pitch))
    height = len(range(right_start, right_stop, pitch))
    if not width or not height:
        return 0

    q = pitch * pitch
    a, b, c = 13 * q, 29 * q * q, 21 * q * q * q

    def F(t):
        x = t * t
        return x * (x - q) * (((2 * x - a) * x + b) * x - c)

    # Python integers retain the tenth powers and all cancellation exactly.
    low = right_start - left_start - lead
    high = low + height * pitch
    span = width * pitch
    scaled = F(high) - F(high - span) - F(low) + F(low - span)
    return fee * width * height + weight * (scaled // (180 * q))
