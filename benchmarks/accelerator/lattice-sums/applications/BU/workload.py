"""Count page accesses while appending fixed-size chunks to a growing record.

In this synthetic storage test a record occupies a contiguous extent with
no spare whole pages. If the next chunk fits, the simulator reads and
rewrites just the last page. If it needs a new page, the simulator copies
the record to a larger extent, reading every old page and writing every
new page. Each write goes to all replicas. Reads use one copy. After each
append a cold verification pass reads the entire updated record once.

Sizes are in bytes. For a record of size s, (s + page_bytes - 1) divided
by page_bytes and rounded down counts all pages, including a partial one.
The initial record is already stored when the test begins.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    page_bytes = rng.choice((2048, 4096, 8192))
    initial = 64 * rng.randint(1, 192)
    chunk = 64 * rng.randrange(3, 16, 2)
    replicas = rng.randint(1, 3)

    # Each chunk is at least 3/128 of a page and less than half a page.
    # Thus 1,000 appends require at least 23 relocations, never adjacent.
    rounded = initial + page_bytes - 1
    before = (chunk, rounded, page_bytes)
    after = (chunk, rounded + chunk, page_bytes)

    # For y pages after relocation, read y-1, write replicas*y and verify y.
    # An in-place append reads one page, writes its copies and verifies y.
    relocate = (-1, 0, replicas + 2, 0, 0, 0, 0, 0, 0, 0)
    inplace = (replicas + 1, 0, 1, 0, 0, 0, 0, 0, 0, 0)
    return n, after, ">", before, relocate, inplace


def direct(n, left, rel, right, yes, no):
    """Simulate each append, carrying the current extent size forward."""
    chunk, rounded, page_bytes = left
    previous = right[1] // right[2]
    replicas = yes[2] - 2
    rewrite = no[0]
    accesses = 0
    for _ in range(n):
        pages = rounded // page_bytes
        if pages > previous:
            accesses += previous + replicas * pages
        else:
            accesses += rewrite
        accesses += pages
        previous = pages
        rounded += chunk
    return accesses
