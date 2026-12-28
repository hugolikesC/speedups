"""Repair a reference row up to the first certified state agreement."""

from itertools import chain, islice
from operator import itemgetter


def _columns(limit, used, source):
    row = bytearray()
    for word in source:
        if not word:
            row.append(255)
            used = 0
            continue
        column = used + 1 if used else 0
        if word + column > limit:
            column = 0
        row.append(column)
        used = column + word
    return used, bytes(row)


def _stock(limit, level, source):
    row = bytearray()
    for code in source:
        level = level + (code - 127) if code != 255 else 0
        if level > limit:
            level = limit
        elif level < 0:
            level = 0
        row.append(level)
    return level, bytes(row)


def _dither(limit, carry, source):
    row = bytearray(len(source))
    for i, gray in enumerate(source):
        if not gray:
            carry = 0
        else:
            carry += gray
            if carry >= limit:
                row[i] = 255
                carry -= limit
    return carry, bytes(row)


def _repair_columns(limit, used, page, sample):
    final, original = sample
    row = bytearray(original)
    for i, word in enumerate(page):
        if not word:
            break
        column = used + 1 if used else 0
        if word + column > limit:
            column = 0
        # Identical placement of the same word determines the next column.
        if column == row[i]:
            break
        row[i] = column
        used = column + word
    else:
        final = used
    return final, bytes(row)


def _repair_stock(limit, level, page, sample):
    final, original = sample
    row = bytearray(original)
    for i, code in enumerate(page):
        if code == 255:
            break
        level += code - 127
        if level < 0:
            level = 0
        elif level > limit:
            level = limit
        if level == row[i]:
            break
        row[i] = level
    else:
        final = level
    return final, bytes(row)


def _repair_dither(limit, carry, page, sample):
    final, original = sample
    row = bytearray(original)
    for i, gray in enumerate(page):
        # Equal output pixels alone do not establish equal carries.
        if not gray:
            break
        carry += gray
        if carry < limit:
            row[i] = 0
        else:
            row[i] = 255
            carry -= limit
    else:
        final = carry
    return final, bytes(row)


def competitor(payload):
    kind, limit, jobs = payload
    if kind == "columns":
        run, repair, marker = _columns, _repair_columns, 0
    elif kind == "stock":
        run, repair, marker = _stock, _repair_stock, 255
    elif kind == "dither":
        run, repair, marker = _dither, _repair_dither, 0
    else:
        raise ValueError("unknown operation")

    # A bounded sample chooses only the execution strategy. With no evidence
    # of reuse, remove page boundaries and run each independent job once.
    probe = tuple(islice(chain.from_iterable(map(itemgetter(1), jobs)), 16))
    if len(set(probe)) == len(probe):
        return tuple(run(limit, state, b"".join(pages)) for state, pages in jobs)

    catalog = {}
    answers = []
    for state, pages in jobs:
        pieces = []
        for page in pages:
            if not page:
                continue
            entry = catalog.get(page)
            if entry is None:
                answer = run(limit, state, page)
                variants = None if page[0] == marker else {state: answer}
                catalog[page] = answer, variants
            else:
                sample, variants = entry
                if variants is None:
                    answer = sample
                else:
                    answer = variants.get(state)
                    if answer is None:
                        answer = repair(limit, state, page, sample)
                        variants[state] = answer
            state, row = answer
            pieces.append(row)
        answers.append((state, b"".join(pieces)))
    return tuple(answers)
