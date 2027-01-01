"""Four different cancellations leaving the sum of the indices."""


def cases():
    def index_sum(label, n, a, b, d, c):
        return label, (n, a, b, d, c), n * (n - 1) // 2

    # r = x+y is -1 below 127 and zero thereafter. The expression
    # x + k*r*(r+1)*(x-y+1) therefore equals x, even at the tie.
    d = 10**15
    k = 500000
    step = index_sum("step", 255, 1 - d, -127, d,
                     (0, k + 1, k, 2*k, 2*k, 0, k, k, -k, -k))

    # Subtracting one from the remainder of 100*x-1 divided by three
    # gives q = 100*x-3*y-2 in {-1, 0, 1}. Expand x + q^3 - q.
    triple = index_sum("triple", 256, 100, -1, 3,
                       (-6, 1101, -33, -60000, 3600, -54,
                        1000000, -90000, 2700, -27))

    # Reflect x to n-1-x. The two numerators sum to two, so the
    # floors after division by three are opposites. All odd powers
    # of y cancel in pairs, with zero at the unpaired middle index.
    n = 10**15 - 1
    mirror = index_sum("mirror", n, 2, 2 - n, 3,
                       (0, 1, -999983, 0, 0, 0, 0, 0, 0, 1000000))

    # In each complete block x = j*d + r, the floor is y = -j-1.
    # The excess over x is (2*x + 2*d*y + d+1)*y^2. Its first
    # factor becomes 2*r-(d-1), summing to zero over the block.
    d = 500000
    blocks = index_sum("blocks", 10**15, -1, -1, d,
                       (0, 1, 0, 0, 0, d + 1, 0, 0, 2, 2*d))
    return step, triple, mirror, blocks
