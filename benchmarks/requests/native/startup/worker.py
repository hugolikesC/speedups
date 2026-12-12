"""One fresh process, one basket, one ordered tuple per incoming event."""
import sys

N, WIDTH = 64, 8
SOURCE, LINE, SECTION, TOTAL = 128, 136, 200, 208


def price(slot):
    return 1050 + 13 * (slot % N) + 37 * (slot // N)


def charge(unit, units, supplier):
    pct = 97 if units >= 24 else 99 if units >= 12 else 100
    goods = (unit * units * pct + 50) // 100
    return goods + ((units + 5) // 6) * (90 + 30 * supplier)


def compute(q, read, ask):
    if q < LINE:
        return read(q)
    if q < SECTION:
        item = q - LINE
        supplier = ask(SOURCE + item // WIDTH)
        return charge(ask(item + N * supplier), read(q), supplier)
    if q < TOTAL:
        start = LINE + WIDTH * (q - SECTION)
        return sum(ask(i) for i in range(start, start + WIDTH))
    return sum(ask(i) for i in range(SECTION, TOTAL))


def direct(initial):
    """Exploit the known formula and rebuild the complete basket by section."""
    state = list(initial)

    def apply(edits, requests):
        for i, x in edits.items():
            state[i] = x
        table = state[:LINE]
        totals = []
        for section in range(8):
            supplier = state[SOURCE + section]
            offset = N * supplier
            start = WIDTH * section
            entries = [charge(state[offset + i], state[LINE + i], supplier)
                       for i in range(start, start + WIDTH)]
            table.extend(entries)
            totals.append(sum(entries))
        table.extend(totals)
        table.append(sum(totals))
        return tuple(map(table.__getitem__, requests))

    return apply


def events(length, suppliers):
    for t in range(length):
        pair, cold = divmod(t, 2)
        item = 29 * pair % N
        g = item // WIDTH
        edits = {}
        if not cold and pair % 8 == 7:
            suppliers[g] ^= 1
            edits[SOURCE + g] = suppliers[g]
        current = item + N * suppliers[g]
        slot = item + N * (suppliers[g] ^ cold)
        edits[slot] = price(slot) + 1 + pair // N
        near = g * WIDTH + (item + 3) % WIDTH
        yield edits, (TOTAL, SECTION + g, LINE + item, LINE + near, current, SOURCE + g, TOTAL)


def main():
    # The driver starts this script in an isolated, minimal checkout.
    sys.path.insert(0, ".")
    _, method, length, library = sys.argv
    suppliers = [g % 2 for g in range(8)]
    initial = (tuple(map(price, range(SOURCE))) + tuple(suppliers)
               + tuple(1 + i * 11 % 36 for i in range(N)))
    if method == "plain":
        apply = direct(initial)
    elif method in ("checked", "trusted"):
        from speedups.nested import NestedQueries
        apply = NestedQueries(initial, TOTAL + 1, compute, trusted=method == "trusted").apply
    elif method == "native":
        from speedups.fastqueries import load
        apply = load(library)(initial, TOTAL + 1, compute).apply
    else:
        raise ValueError("unknown method")
    write = sys.stdout.buffer.write
    for edits, requests in events(int(length), suppliers):
        write((repr(apply(edits, requests)) + "\n").encode("ascii"))
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
