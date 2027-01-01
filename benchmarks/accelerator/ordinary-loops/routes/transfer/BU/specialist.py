"""Sum walking offsets along the signposted route to the sales stall.

Every move except the stall's self-loop advances in the shuffled tour order.
There are at most len(links) - 1 such moves. The stall costs zero forever,
so neither a visited table nor a calculation for the remaining stops is needed.
"""


def total(n, initial, links, extra_metres):
    offset = 0
    gallery = initial
    for _ in range(min(n, len(links) - 1)):
        destination = links[gallery]
        # A regular gallery can also cost zero when it is exactly 30 metres.
        if destination == gallery:
            break
        offset += extra_metres[destination]
        gallery = destination
    return offset
