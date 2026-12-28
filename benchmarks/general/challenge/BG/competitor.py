"""One unchanged head, a mutable interval, and a lazily extended suffix."""


def _row(start, text):
    quote, escape, column, width = start
    for ch in text:
        if escape:
            escape = False
        elif ch == "\\":
            escape = True
            continue
        elif ch == '"':
            quote = not quote
            continue
        elif ch == "," and not quote:
            column += 1
            width = 0
            continue
        width += 1
    return quote, escape, column, width


def _orders(start, moves):
    balance, lost = start
    for move in moves:
        balance += move
        if balance < 0:
            balance -= move
            lost -= move
    return balance, lost


def _paint(start, layers):
    r, g, b = start
    for x, y, z, a in layers:
        # Extract the integer old channel from the rounded division.
        r += ((x - r) * a + 127) // 255
        g += ((y - g) * a + 127) // 255
        b += ((z - b) * a + 127) // 255
    return r, g, b


def competitor(payload):
    kind, initial, items, requests = payload
    ledger = kind == "stock"
    fields = kind == "fields"
    advance = _orders if ledger else _row if fields else _paint
    live = list(items)
    # Cheap ledger operations tolerate a short unindexed leading window.
    lo = 0
    hi = min(16, len(live)) if ledger else 0
    head = initial
    tails = {}
    answers = []
    answer = None

    for at, drop, put, read in requests:
        if drop or put:
            if at != len(live):
                if at + drop <= hi:
                    # The same suffix has moved, but its offsets are intact.
                    hi += len(put) - drop
                    if at < lo:
                        lo = at
                        head = None
                else:
                    # Start a new suffix after the changed region.
                    lo, hi = at, at + len(put)
                    head = None
                    tails.clear()
            live[at:at + drop] = put

            if (ledger and answer is not None and initial[0] >= 0
                    and answer[1] == initial[1] and not drop
                    and len(put) == 1 and put[0] >= 0):
                # Adding supply cannot spoil a previously all-filled ledger.
                answer = answer[0] + put[0], answer[1]
            else:
                answer = None

        if not read:
            continue
        if answer is None:
            if head is None:
                head = advance(initial, live[:lo]) if lo else initial
            state = advance(head, live[lo:hi]) if lo < hi else head
            length = len(live) - hi
            if length == 0:
                answer = state
            else:
                # Only control state determines future decisions. Additive
                # counters are restored separately at the end of the suffix.
                if ledger:
                    key = state[0]
                elif fields:
                    key = state[:2]
                else:
                    key = state
                hit = tails.get(key)
                if hit is None:
                    done = 0
                    if ledger:
                        end = key, 0
                    elif fields:
                        end = key + (0, 0)
                    else:
                        end = key
                    if len(tails) >= 16:
                        tails.clear()
                else:
                    done, end = hit
                if done < length:
                    end = advance(end, live[hi + done:])
                    tails[key] = length, end
                if ledger:
                    answer = end[0], state[1] + end[1]
                elif fields:
                    quote, escape, columns, width = end
                    answer = (quote, escape, state[2] + columns,
                              width if columns else state[3] + width)
                else:
                    answer = end
        answers.append(answer)

    return tuple(answers), tuple(live)
