"""Price binary bin labels by counting slots and coloured tabs separately.

Bit position i needs a slot on labels 2**i through n - 1. Summing these
lengths gives w*n - (2**w - 1) for w = n.bit_length(). This also gives
zero for an empty order or the blank label alone. Leading zeros have
no tabs, so the tab count can use fixed-width blocks. Taking the shorter
of the excess and the missing suffix leaves at most n // 3 labels.
"""


def total(n, slot_cents, tab_cents):
    width = n.bit_length()
    slots = width * n - (1 << width) + 1
    tabs = 0
    while n > 1:
        half = 1 << (width - 1)
        tail = n - half
        gap = half - tail
        if tail <= gap:
            # Below half, each lower bit is set on half the labels.
            # The tail adds a leading one and restarts the lower bits.
            tabs += (width - 1) * (half >> 1) + tail
            n = tail
        else:
            # All 2*half labels have width*half tabs in total. The last
            # gap labels complement the first gap labels in reverse order.
            tabs += width * tail
            n = gap
        width = n.bit_length()
    return slots * slot_cents + tabs * tab_cents
