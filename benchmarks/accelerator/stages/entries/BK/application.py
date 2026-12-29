"""Turn pick tickets into display keys for a serpentine warehouse route."""


def label():
    return 'Warehouse pick board in walking order'


def make(seed, n, k):
    """Assign distinct ticket numbers and cycle through k storage locations."""
    per_aisle = 26 * 8 * 26
    capacity = 64 * per_aisle
    start = seed * (per_aisle - 1)
    tickets = []
    for i in range(n):
        position = (start + (i % k) * (per_aisle + 1)) % capacity
        aisle, offset = divmod(position, per_aisle)
        bay, offset = divmod(offset, 8 * 26)
        level, bin_index = divmod(offset, 26)
        location = b'%02d-%c-%02d-%c' % (aisle + 1, 65 + bay, level + 1, 65 + bin_index)
        # Different ticket sources print the same location in either case.
        if (seed + i // k) % 2:
            location = location.lower()
        tickets.append(b'P%d-%04d ' % (seed, i + 1) + location)
    return tuple(tickets)


def prepare(item):
    """Read the fixed-width location at the end of the ticket."""
    return item[-9:].upper()


def finish(value):
    """Order bays and bins in the walking direction, levels bottom first."""
    aisle, bay, level, slot = value.split(b'-')
    if int(aisle) % 2:
        return aisle + bay + level + slot
    # ASCII A and Z sum to 155. Subtraction reverses the alphabet.
    return b'%s%c%s%c' % (aisle, 155 - bay[0], level, 155 - slot[0])


def fast(items):
    if not items:
        return ()
    letters = b'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    mirror = bytes.maketrans(letters, letters[::-1])
    keys = {}
    result = []
    for ticket in items:
        address = ticket[-9:].upper()
        key = keys.get(address)
        if key is None:
            key = address.replace(b'-', b'')
            # The last decimal digit and the aisle number have equal parity.
            if (address[1] & 1) == 0:
                key = key.translate(mirror)
            keys[address] = key
        result.append(key)
    return tuple(result)
