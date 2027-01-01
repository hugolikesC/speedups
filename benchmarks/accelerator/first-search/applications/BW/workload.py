"""Search sound check logs for sockets on a stage patch panel.

Queries alternate between main and spare sockets. Every take uses the main
sockets and a changing selection of spares. Some spares stay unplugged for
the entire session. Only the final routing record uses uppercase rack
letters, each followed by a fixed number of digits identifying the socket.
"""

from random import Random


def generate(seed, count, length, terms):
    rng = Random(seed)
    # A through M carry the main inputs. N through Z hold the spares.
    digits = len(str((terms - 1) // 26))
    slots = 10 ** digits
    banks = []
    for first in (ord("A"), ord("N")):
        bank = [b"%c%0*d" % (rack, digits, slot)
                for rack in range(first, first + 13) for slot in range(slots)]
        rng.shuffle(bank)
        banks.append(bank)
    words = tuple(banks[i % 2][i // 2] for i in range(terms))
    main = words[::2]
    spares = words[1::2]
    available = rng.sample(spares, max(0, len(spares) - max(2, terms // 4)))

    files = []
    record = b"%05d ms   rms -%02d db   peak -%02d db\n"
    record_size = len(record % (0, 0, 0))
    for take in range(count):
        active = list(main) + rng.sample(available, (len(available) + 1) // 2)
        rng.shuffle(active)
        footer = b"\nrouting " + b"".join(active) + b"\n"
        header = b"take %05d   input levels\n" % (take + 1)
        room = length - len(header) - len(footer)
        readings = b"".join(
            record % (tick * 20, rng.randint(20, 48), rng.randint(1, 19))
            for tick in range(room // record_size)
        )
        files.append(header + readings.ljust(room) + footer)
    return tuple(files), words
