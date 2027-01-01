"""Total the printed pages using integer division and a shrinking remainder.

Adding one less than a page of listings makes each rounded count a floor.
Whole pages in the starting count and in each new batch give an arithmetic
progression. For the remainders, count how many editions reach each page
boundary. Reading those boundaries backwards gives another floor sum with
a smaller divisor, so the number of steps grows at most logarithmically
with page capacity.
"""


def total(editions, initial_products, new_products, per_page):
    if editions <= 0:
        return 0
    start = initial_products + per_page - 1
    if editions == 1 or new_products == 0:
        return editions * (start // per_page)

    count, step, width = editions, new_products, per_page
    if width < 0:
        start, step, width = -start, -step, -width
    pages = 0
    while True:
        base, start = divmod(start, width)
        growth, step = divmod(step, width)
        pages += count * (2 * base + (count - 1) * growth) // 2

        # If the last edition falls short of one page, all remainders do.
        end = start + count * step
        if end < width + step:
            return pages

        # Boundary j is reached by (end - j * width) // step editions.
        # Start at j = end // width and work back toward the first boundary.
        count, start = divmod(end, width)
        width, step = step, width
