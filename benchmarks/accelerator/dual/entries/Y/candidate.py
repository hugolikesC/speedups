"""Reuse completed output positions for equal primitive intermediate values."""


def run(prepare, finish, items):
    size = len(items)
    if not size:
        return ()
    try:
        if size == 1:
            return (finish(prepare(items[0])),)

        output = [None] * size
        numbers, text, binary = {}, {}, {}
        active = None
        capacity = 4096
        check_at = capacity - 1
        full = False
        for position, item in enumerate(items):
            value = prepare(item)
            kind = type(value)
            if kind is not active:
                # Only exact built-ins enter a table. In particular, never
                # compare bytes to text or hash an arbitrary object's type.
                if kind is int:
                    table = numbers
                elif kind is str:
                    table = text
                elif kind is bytes:
                    table = binary
                else:
                    output[position] = finish(value)
                    continue
                active = kind
                locate = table.get if full else table.setdefault

            # Stored positions are strictly earlier. The current position
            # doubles as the missing marker, so no answer needs inspection.
            first = locate(value, position)
            if first != position:
                output[position] = output[first]
                continue
            output[position] = finish(value)

            # Each later position can insert at most one key. Only count
            # again on the first miss at or beyond the earliest possible fill.
            if position >= check_at:
                if full:
                    # At capacity locate was get, so this miss has not yet
                    # inserted a key. Release space before installing it.
                    largest = max((numbers, text, binary), key=len)
                    largest.clear()
                    table[value] = position
                free = capacity - len(numbers) - len(text) - len(binary)
                check_at = position + free
                full = free == 0
                locate = table.get if full else table.setdefault
        return tuple(output)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
