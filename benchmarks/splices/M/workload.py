"""Live word and line-break counts for a manuscript stored as bytes."""

from random import Random


# Byte values 9 through 13 and 32 separate words. All others belong to words.
_WORD = b"\1" * 9 + b"\0" * 5 + b"\1" * 18 + b"\0" + b"\1" * 223


def _counts(data):
    bits = data.translate(_WORD)
    words = bits[0] + bits.count(b"\0\1") if bits else 0
    cr = data.count(b"\r")
    lf = data.count(b"\n")
    breaks = cr + lf - (data.count(b"\r\n") if cr and lf else 0)
    return words, breaks


def scan(data):
    if not data:
        return 0, 0, 0, None, None
    words, breaks = _counts(data)
    return len(data), words, breaks, data[0], data[-1]


def merge(a, b):
    if not a[0]:
        return b
    if not b[0]:
        return a
    joined = _WORD[a[4]] & _WORD[b[3]]
    crlf = a[4] == 13 and b[3] == 10
    return a[0] + b[0], a[1] + b[1] - joined, a[2] + b[2] - crlf, a[3], b[4]


def _contribution(part, left, right):
    """Counts for the middle piece, including corrections at its joins."""
    if not part:
        return -(_WORD[left] & _WORD[right]), -(left == 13 and right == 10)
    a, b = part[0], part[-1]
    if len(part) == 1:
        words, breaks = _WORD[a], a in (10, 13)
    else:
        words, breaks = _counts(part)
    words -= (_WORD[left] & _WORD[a]) + (_WORD[b] & _WORD[right])
    breaks -= (left == 13 and a == 10) + (b == 13 and right == 10)
    return words, breaks


class _Draft:
    """A movable gap and a one-byte context on either side of each splice."""

    def __init__(self, initial):
        self.buf = bytearray(initial)
        self.cursor = 0
        self.answer = scan(initial)

    def value(self):
        return self.answer

    def _part(self, start, stop):
        buf, cursor = self.buf, self.cursor
        gap = len(buf) - self.answer[0]
        if not gap or stop <= cursor:
            return buf[start:stop]
        if start >= cursor:
            return buf[start + gap:stop + gap]
        return buf[start:cursor] + buf[cursor + gap:stop + gap]

    def _write(self, start, stop, data):
        buf, cursor = self.buf, self.cursor
        gap = len(buf) - self.answer[0]
        if start == stop == cursor and len(data) <= gap:
            end = start + len(data)
            buf[start:end] = data
            self.cursor = end
            return
        if stop - start == len(data):
            # Equal-length corrections need no cursor motion.
            if stop <= cursor or not gap:
                buf[start:stop] = data
            elif start >= cursor:
                buf[start + gap:stop + gap] = data
            else:
                buf[start:cursor] = data[:cursor - start]
                buf[cursor + gap:stop + gap] = data[cursor - start:]
            return

        # Move only surviving bytes between the gap and the edited range.
        if gap and stop < cursor:
            buf[stop + gap:cursor + gap] = buf[stop:cursor]
        elif gap and start > cursor:
            buf[cursor:start] = buf[cursor + gap:start + gap]
        # The replaced bytes and old gap now occupy [start, stop + gap).
        spare = gap + stop - start - len(data)
        if not gap or spare < 0 or spare > 512:
            spare = 256
        buf[start:stop + gap] = data + bytes(spare)
        self.cursor = start + len(data)

    def replace(self, start, stop, data):
        n, words, breaks, first, last = self.answer
        removed = stop - start
        if not removed and not data:
            return self.answer
        if 2 * removed >= n:
            # A large cut is cheaper to handle from the surviving pieces.
            buf = self._part(0, start)
            buf.extend(data)
            buf.extend(self._part(stop, n))
            self.buf, self.cursor = buf, 0
            self.answer = scan(buf)
            return self.answer

        # A space at a missing edge contributes no join correction.
        buf, cursor = self.buf, self.cursor
        gap = len(buf) - n
        left = buf[start - 1 + (gap if start > cursor else 0)] if start else 32
        right = buf[stop + (gap if stop >= cursor else 0)] if stop < n else 32
        cut = self._part(start, stop) if removed else b""
        before_w, before_b = _contribution(cut, left, right)
        after_w, after_b = _contribution(data, left, right)
        self._write(start, stop, data)
        if not start:
            first = data[0] if data else right
        if stop == n:
            last = data[-1] if data else left
        self.answer = (n + len(data) - removed, words + after_w - before_w,
                       breaks + after_b - before_b, first, last)
        return self.answer


def special(initial, scan, merge):
    return _Draft(initial)


def cases(seed: int):
    rng = Random(seed)

    def choose(items):
        return items[int(rng.random() * len(items))]

    times = ("Before sunrise", "At low water", "By noon", "After supper", "Late in the watch")
    scenes = (
        "the rain erased the far bank", "the ebb exposed a row of black pilings",
        "the pilot heard a bell beyond the shoals", "a seal trailed us down the narrows",
        "a single lamp appeared on the headland", "the wind scattered the fog",
        "two empty skiffs drifted past", "a flock of terns lifted from the spit",
    )
    tasks = (
        "I measured the channel with a knotted line",
        "We put the oars away and let the current turn us",
        "The pilot unfolded a chart with a hole where the inlet should be",
        "I marked the edge of the sandbar in blue pencil",
        "We hauled a length of wet rope over the rail",
        "I dried the pages of my notebook against the kettle",
    )
    endings = (
        "Nobody spoke until the last buoy had slipped behind us.",
        "The sound carried all the way to the dunes.",
        "On the chart, the whole crossing took the width of my thumb.",
        "A tide mark ran like a seam along the stone.",
        "The water was so clear I could count the shells below us.",
    )
    compounds = ((b"light", b"house"), (b"life", b"boat"), (b"sea", b"wall"),
                 (b"watch", b"tower"), (b"break", b"water"), (b"ship", b"yard"))
    leads = (b" I made a sketch of the", b" We passed the", b" Fog hid the",
             b" We lost sight of the", b" A gull circled the")
    title = b"The Water Book"
    draft = bytearray(title + b"\n\n")
    marks = []
    for chapter in range(14):
        draft.extend(f"Passage {chapter + 1}\n\n".encode())
        target = 2 + int(rng.random() * 15)
        for entry in range(20):
            prose = f"{choose(times)} {choose(scenes)}. {choose(tasks)}. {choose(endings)}"
            draft.extend(prose.encode())
            if entry == target:
                draft.extend(choose(leads))
                left, right = choose(compounds)
                marks.append((len(draft), left, right))
                # A transcribed word has either an extra space or a missing one.
                draft.extend(left + right if chapter % 2 else b" " + left + b" " + right)
                draft.extend(b" near dawn.")
                if chapter % 3 == 1:
                    draft.extend(b" The ink ran. The ink ran.")
            draft.extend(b"\n\n")

    edits = []
    delta = 0

    def edit(pos, remove, insert):
        nonlocal delta
        edits.append((pos, pos + remove, insert))
        delta += len(insert) - remove

    new_title = b"Notes from the Outer Channel"
    edit(0, len(title), new_title)
    for chapter, (mark, left, right) in enumerate(marks):
        pos = mark + delta
        if chapter % 2:
            edit(pos, 0, b" ")
        else:
            edit(pos + 1 + len(left), 1, b"")
        pos += 1
        for char in choose((b"old ", b"red ", b"grey ", b"low ", b"pale ")):
            edit(pos, 0, bytes([char]))
            pos += 1
        pos += len(left) + len(right)
        phrase = choose((b" at dusk", b" at sunset", b" as the tide turned", b" just before the rain"))
        edit(pos, len(b" near dawn"), phrase)
        pos += len(phrase) + 1
        if chapter % 3 == 0:
            edit(pos, 0, "\r\n\r\n“Keep that page,” the pilot said. “We may need it again.”".encode())
        elif chapter % 3 == 1:
            edit(pos, len(b" The ink ran."), b"")
        else:
            edit(pos, 2, b" ")
    edit(len(draft) + delta, 0, b"That night I put the chart back in its case.\n")
    # Move two untouched paragraphs ahead of the first chapter as a prologue.
    heading = len(b"Passage 1\n\n")
    begin = len(title) + 2 + heading
    end = draft.index(b"\n\n", draft.index(b"\n\n", begin) + 2) + 2
    prologue = bytes(draft[begin:end])
    edit(len(new_title) + 2 + heading, len(prologue), b"")
    edit(len(new_title) + 2, 0, prologue)
    return {"manuscript-counts": (bytes(draft), scan, merge, edits)}
