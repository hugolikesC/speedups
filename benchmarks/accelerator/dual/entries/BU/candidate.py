"""Reuse completed output positions for primitive inputs and intermediates."""


def _reserve(width, numbers, text, binary):
    if len(numbers) + len(text) + len(binary) + width > 4096:
        numbers.clear()
        text.clear()
        binary.clear()


def run(prepare, finish, items):
    try:
        n = len(items)
        if n < 16:
            return tuple([finish(prepare(x)) for x in items])

        raw_int, raw_str, raw_bytes = {}, {}, {}
        mid_int, mid_str, mid_bytes = {}, {}, {}
        out = [None] * n

        for start in range(0, n, 2048):
            end = min(start + 2048, n)
            if start:
                _reserve(end - start, raw_int, raw_str, raw_bytes)
                _reserve(end - start, mid_int, mid_str, mid_bytes)

            # One early source hit keeps that index active through this window.
            index_until = start + 32
            for pos in range(start, end):
                item = items[pos]
                if pos < index_until:
                    kind = type(item)
                    if kind is int:
                        first = raw_int.setdefault(item, pos)
                    elif kind is str:
                        first = raw_str.setdefault(item, pos)
                    elif kind is bytes:
                        first = raw_bytes.setdefault(item, pos)
                    else:
                        first = pos
                    if first != pos:
                        index_until = end
                        out[pos] = out[first]
                        continue

                value = prepare(item)
                kind = type(value)
                if kind is int:
                    first = mid_int.setdefault(value, pos)
                elif kind is str:
                    first = mid_str.setdefault(value, pos)
                elif kind is bytes:
                    first = mid_bytes.setdefault(value, pos)
                else:
                    first = pos
                out[pos] = finish(value) if first == pos else out[first]

        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("a stage raised StopIteration") from error
