"""Reuse a previously verified array suffix after a fixed-size window slides."""
from collections import deque
import re

if __package__:
    from .schema import PARSE_ERRORS
else:
    from schema import PARSE_ERRORS


_SPACE = re.compile(r'[ \r\n\t]*')


class Window:
    """Starts are logical positions. Subtract base to index the current text."""

    __slots__ = ('source', 'starts', 'base', 'end', 'item', 'capacity')

    def __init__(self, text, starts, end, item, capacity):
        self.source = text
        self.starts = deque(starts)
        self.base = 0
        self.end = end
        self.item = item
        self.capacity = capacity

    def match(self, data_size, text, decoder):
        if data_size > self.capacity:
            return -1
        p = _SPACE.match(text).end()
        if not text.startswith('[', p):
            return -1
        first = _SPACE.match(text, p+1).end()
        probe = text[first:first+48]
        if not probe:
            return -1
        for k in range(1, min(16, len(self.starts)//2)+1):
            old = self.starts[k]-self.base
            width = self.end-old
            if (first+width >= len(text)
                    or not self.source.startswith(probe[:width], old)
                    or not text.startswith(self.source[old:self.end], first)):
                continue
            p = first+width
            # Only a delimiter proves the old final token is complete. Once
            # the overlap and comma agree, try the append exactly once.
            comma = _SPACE.match(text, p).end()
            if not text.startswith(',', comma):
                continue
            base = self.starts[k]-first
            new = []
            try:
                for _ in range(k):
                    if not text.startswith(',', comma):
                        return -1
                    start = _SPACE.match(text, comma+1).end()
                    value, p = decoder.raw_decode(text, start)
                    if not self.item.check(value, 1):
                        return -1
                    new.append(start+base)
                    comma = _SPACE.match(text, p).end()
            except PARSE_ERRORS:
                return -1
            if (not text.startswith(']', comma)
                    or _SPACE.match(text, comma+1).end() != len(text)):
                return -1
            # No state is committed on a partial match. The old
            # positions translate by exactly the same displacement.
            for _ in range(k):
                self.starts.popleft()
            self.starts.extend(new)
            self.source, self.end, self.base = text, p, base
            return k
        return -1
