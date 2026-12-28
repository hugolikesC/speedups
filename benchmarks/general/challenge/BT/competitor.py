"""Online timeline edits using the algebra of each operation family."""


def _transfer(rules, tokens, edits):
    # At the cut, loads are origin bitsets. finish maps a depot at the cut
    # to its final terminal. A crossed step needs just one undo word.
    live = [rules[i] for i in tokens]
    finish = list(range(256))
    undo = [0] * len(live)
    for i in reversed(range(len(live))):
        a, b = live[i]
        undo[i] = finish[a]
        finish[a] = finish[b]
    loads = [1 << i for i in range(256)]
    arrivals = [0] * 256
    for depot, mask in zip(finish, loads):
        arrivals[depot] |= mask

    cut = 0
    answers = []
    for p, code, key in edits:
        while cut < p:
            a, b = live[cut]
            finish[a] = undo[cut]
            undo[cut] = moved = loads[a]
            loads[a] = 0
            loads[b] |= moved
            cut += 1
        while cut > p:
            cut -= 1
            a, b = live[cut]
            moved = undo[cut]
            loads[b] ^= moved
            loads[a] = moved
            undo[cut] = finish[a]
            finish[a] = finish[b]

        # Remove the old edge and insert the new one. XOR toggles exactly
        # the moved origins, cancelling when the terminals coincide.
        a, b = live[p]
        finish[a] = undo[p]
        moved = loads[a]
        arrivals[finish[b]] ^= moved
        arrivals[finish[a]] ^= moved
        a, b = live[p] = rules[code]
        undo[p] = moved = loads[a]
        arrivals[finish[a]] ^= moved
        arrivals[finish[b]] ^= moved
        loads[a] = 0
        loads[b] |= moved
        cut = p + 1

        hits = arrivals[key]
        answers.append((hits.bit_count(), (hits & -hits).bit_length() - 1))
    return tuple(answers)


def _charge(rules, tokens, edits):
    # A stretch acts as x -> clamp(x + shift, low, high), with low and high
    # the actual results at 0 and 255. The empty stretch is the identity.
    steps = [rules[i] for i in tokens]
    left, right = 0, len(steps)
    bounds = [(0, 0, 255)] * (right + 1)
    answers = []
    for p, code, level in edits:
        if left < p:
            shift, low, high = bounds[left]
            while left < p:
                d = steps[left]
                shift += d
                low += d
                high += d
                if low < 0:
                    low = 0
                    if high < 0:
                        high = 0
                elif high > 255:
                    high = 255
                    if low > 255:
                        low = 255
                left += 1
                bounds[left] = shift, low, high
        if right > p + 1:
            shift, low, high = bounds[right]
            while right > p + 1:
                right -= 1
                shift += steps[right]
                if shift > low:
                    low = high if shift > high else shift
                elif shift + 255 < high:
                    high = low if shift + 255 < low else shift + 255
                bounds[right] = shift, low, high

        left, right = p, p + 1
        steps[p] = rules[code]
        shift, low, high = bounds[left]
        level += shift
        if level < low:
            level = low
        elif level > high:
            level = high
        shift, low, high = bounds[right]
        # Suffix endpoint saturation already clips the edited step's output.
        level += steps[p] + shift
        answers.append(low if level < low else high if level > high else level)
    return tuple(answers)


def _levels(maps, pixels, book, stream, answers):
    # Compact adjacent pairs bottom-up. Carry an odd last child as-is.
    levels = []
    while len(maps) > 1:
        levels.append(maps)
        pairs = [a.translate(b) for a, b in zip(maps[::2], maps[1::2])]
        if len(maps) % 2:
            pairs.append(maps[-1])
            maps.append(bytes(range(256)))
        maps = pairs
    answers.append(pixels.translate(maps[0]))
    for pos, code, _ in stream:
        value = book[code]
        if levels and levels[0][pos] == value:
            answers.append(answers[-1])
            continue
        for row in levels:
            row[pos] = value
            pos &= -2
            value = row[pos].translate(row[pos + 1])
            pos >>= 1
        answers.append(pixels.translate(value))
    return tuple(answers)


def _palette(rules, tokens, pixels, edits):
    alphabet = bytes(range(256))
    book = []
    for start, end, shift in rules:
        band = alphabet[start:end]
        book.append(alphabet[:start] + band[shift:] + band[:shift] + alphabet[end:])
    maps = [book[i] for i in tokens]
    stream = iter(edits)
    p, code, _ = next(stream)
    maps[p] = book[code]

    # A forward sweep leaves all not-yet-visited suffixes immutable.
    prior = alphabet
    for step in maps[:p]:
        prior = prior.translate(step)
    tail = [alphabet] * (len(maps) + 1)
    for j in range(len(maps) - 1, p, -1):
        tail[j] = maps[j].translate(tail[j + 1])
    through = prior.translate(maps[p])
    answers = [pixels.translate(through.translate(tail[p + 1]))]
    for q, code, _ in stream:
        value = book[code]
        if q < p:
            maps[q] = value
            del tail
            return _levels(maps, pixels, book, stream, answers)
        if q > p:
            prior = through
            if q > p + 1:
                for step in maps[p + 1:q]:
                    prior = prior.translate(step)
            p = q
        if maps[p] == value:
            answers.append(answers[-1])
            through = prior.translate(value)
            continue
        maps[p] = value
        through = prior.translate(value)
        answers.append(pixels.translate(through.translate(tail[p + 1])))
    return tuple(answers)


def competitor(payload):
    kind, rules, tokens, source, edits = payload
    if not edits:
        return ()
    if kind == "transfer":
        return _transfer(rules, tokens, edits)
    if kind == "charge":
        return _charge(rules, tokens, edits)
    return _palette(rules, tokens, source, edits)
