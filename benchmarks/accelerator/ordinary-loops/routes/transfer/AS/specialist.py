"""Price all block codes below n by extending its base digits from the left."""


def total(n, base, index_ms, cut_ms):
    if n < 2:
        return 0
    digits = []
    while n:
        n, digit = divmod(n, base)
        digits.append(digit)

    # The cubes of 0 through k-1 sum to the square of k choose 2.
    block = base * index_ms + cut_ms * (base * (base - 1) // 2) ** 2
    prefix = prefix_cost = subtotal = 0
    for digit in reversed(digits):
        # Each code below prefix gets a full block of base suffixes.
        # Prefix itself gets only suffixes 0 through digit-1. The blank
        # block was counted with a zero suffix, so remove its indexing fee.
        subtotal = (
            base * subtotal
            + prefix * block
            + digit * (prefix_cost + index_ms)
            + cut_ms * (digit * (digit - 1) // 2) ** 2
            - index_ms
        )
        prefix = prefix * base + digit
        prefix_cost += index_ms + cut_ms * digit**3
    return subtotal
