"""Reuse unchanged, disjoint JSON values from an already validated document."""
from __future__ import annotations

import json
from math import isqrt
import re

if __package__:
    from .schema import PARSE_ERRORS
    from .window import Window
else:
    from schema import PARSE_ERRORS
    from window import Window


_SPACE = re.compile(r'[ \t\r\n]*')
_DIGITS = '0123456789'
_CONTINUES = '0123456789.eE'
_MAX_SLOTS = 2048
_MAX_LEVELS = 6


class _TooMany(Exception):
    pass


class Layout:
    __slots__ = ('parts', 'tail', 'size', '_slots', '_training', '_fast', '_fast_misses',
                 'fast_hits', '_blocks', '_unit', '_window', 'window_hits')

    def __init__(self, parts, tail, size, capacity, window):
        self.parts = parts
        self.tail = tail
        self._unit = self.size = size
        self._blocks = None
        if len(parts) >= 96 and 2*size <= capacity:
            # A sparse update to a long row should not visit every element.
            # Each block includes its first delimiter and its last token.
            width = isqrt(len(parts))
            self._blocks = []
            for i in range(0, len(parts), width):
                group = parts[i:i+width]
                fixed = ''.join(a+b for a, b, _, _ in group)
                self._blocks.append((i, group, fixed))
            self.size += size
        self._window = window
        self.window_hits = 0
        if window is not None:
            self.size += window.capacity
        self._slots = set()
        self._training = 3 if len(parts) >= 12 and self.size+size <= capacity else 0
        self._fast = None
        self._fast_misses = self.fast_hits = 0

    def _specialize(self):
        # Keep the original plan. Merge usually constant children into the
        # fixed text between often-changing fields for an additional fast path.
        if not 0 < len(self._slots)*3 < len(self.parts):
            return
        compact, fixed = [], []
        for i, (literal, old, node, depth) in enumerate(self.parts):
            fixed.append(literal)
            if i in self._slots:
                compact.append((''.join(fixed), old, node, depth))
                fixed = []
            else:
                fixed.append(old)
        self._fast = compact, ''.join(fixed)+self.tail
        self.size += self._unit  # Includes shared string references.

    def match(self, text, decoder, data_size):
        """Return the number of rechecked fields on success, or -1 to retry.

        A parse failure inside a slot never proves that the whole input is
        invalid. A different object shape could still be legal.
        """
        if self._window is not None and self.window_hits:
            changed = self._window.match(data_size, text, decoder)
            if changed >= 0:
                self.window_hits += 1
                return changed
        if self._fast is not None:
            changes = self._probe(text, decoder, *self._fast)
            if changes >= 0:
                self.fast_hits += 1
                self._fast_misses = 0
                return changes
            self._fast_misses += 1
            if self._fast_misses >= 2:
                self._fast = None
                self.size -= self._unit
        seen = [] if self._training else None
        changes = self._probe(text, decoder, self.parts, self.tail, seen, self._blocks)
        if changes < 0 and self._window is not None and not self.window_hits:
            changed = self._window.match(data_size, text, decoder)
            if changed >= 0:
                self.window_hits += 1
                return changed
        if changes >= 0 and seen is not None:
            self._slots.update(seen)
            self._training -= 1
            if not self._training:
                self._specialize()
        return changes

    @staticmethod
    def _probe(text, decoder, parts, tail, seen=None, blocks=None):
        i = 0
        changes = 0
        try:
            for offset, group, fixed in (blocks or ((0, parts, None),)):
                if fixed is not None and text.startswith(fixed, i):
                    end = i + len(fixed)
                    if not (fixed[-1] in _DIGITS and end < len(text) and text[end] in _CONTINUES):
                        i = end
                        continue
                for j, (literal, old, node, depth) in enumerate(group, offset):
                    if not text.startswith(literal, i):
                        return -1
                    i += len(literal)
                    end = i + len(old)
                    if text.startswith(old, i) and not (
                        old[-1] in _DIGITS and end < len(text) and text[end] in _CONTINUES
                    ):
                        i = end
                        continue
                    changes += 1
                    if seen is not None:
                        seen.append(j)
                    if changes > 12:
                        return -1
                    value, i = decoder.raw_decode(text, i)
                    if not node.check(value, depth):
                        return -1
        except PARSE_ERRORS:
            return -1
        if i + len(tail) != len(text) or not text.startswith(tail, i):
            return -1
        return changes


def learn(text, root, value, byte_size, capacity):
    """Partition one *validated* object or array at complete child values.

    Container keys, punctuation and intervening whitespace belong to fixed
    literal regions. A changed child value is decoded at its original depth.
    """
    left = _SPACE.match(text).end()
    if text[left] not in '{[':
        return None
    # The seed was already decoded and checked. The ordinary scanner is
    # used solely for key names and token endpoints here. Values decoded
    # by it are discarded. Changed fields always use the strict decoder.
    boundary_reader = json.JSONDecoder()
    spans = []
    starts = []
    last = 0
    cutoff = max(384, len(text)//192)

    def visit(start, node, depth, known):
        nonlocal last
        is_object = text[start] == '{'
        end_char = '}' if is_object else ']'
        pos = _SPACE.match(text, start+1).end()
        index = 0
        while text[pos] != end_char:
            key = None
            if is_object:
                key, pos = boundary_reader.raw_decode(text, pos)
                pos = _SPACE.match(text, pos).end()
                if text[pos] != ':':
                    raise ValueError('invalid seed member')
                pos = _SPACE.match(text, pos+1).end()
            child = node.child(key)
            actual = known[key if is_object else index]
            index += 1
            container = depth < _MAX_LEVELS and text[pos] in '[{'
            if container and len(actual) >= 32:
                # Visit broad containers once, avoiding a redundant decode.
                end = visit(pos, child, depth+1, actual)
            else:
                _, end = boundary_reader.raw_decode(text, pos)
                if container and end-pos > cutoff:
                    if visit(pos, child, depth+1, actual) != end:
                        raise ValueError('inconsistent seed span')
                else:
                    spans.append((pos, end, child, depth))
                    if len(spans) > _MAX_SLOTS:
                        raise _TooMany
            if depth == 1 and not is_object:
                starts.append(pos)
                last = end
            pos = _SPACE.match(text, end).end()
            if text[pos] == ',':
                pos = _SPACE.match(text, pos+1).end()
            elif text[pos] != end_char:
                raise ValueError('invalid seed boundary')
        return pos+1
    try:
        visit(left, root, 1, value)
    except _TooMany:
        return None
    if not spans:
        return None
    boundary = 0
    parts = []
    for start, end, node, depth in spans:
        parts.append((text[boundary:start], text[start:end], node, depth))
        boundary = end
    window = None
    available = capacity-byte_size*(2 if len(parts) >= 96 else 1)
    if len(starts) >= 16 and available >= byte_size:
        reserve = min(available, byte_size+max(64, byte_size//4))
        window = Window(text, starts, last, root.item, reserve)
    return Layout(parts, text[boundary:], byte_size, capacity, window)
