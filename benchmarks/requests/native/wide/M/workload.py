"""Velocity previews and onset meters in an eight-track arrangement editor."""

from operator import itemgetter
from random import Random

_CLIPS = 384
_NOTES = _CLIPS * 16
_REGIONS = 192
_SUMMARY = _CLIPS + 20 * _REGIONS
_COUNT = _SUMMARY + 48


def _compute(q, read, ask):
    if q < _CLIPS:
        return bytes(read(i) for i in range(16 * q, 16 * q + 16))
    if q >= _SUMMARY:
        section, peak = divmod(q - _SUMMARY, 2)
        first = _CLIPS + 160 * section + 18 + peak
        measures = (ask(i) for i in range(first, first + 160, 20))
        return max(measures) if peak else sum(measures)

    region, field = divmod(q - _CLIPS, 20)
    base = q - field
    if field < 8:
        start = _NOTES + 19 * region
        bit = 1 << field
        if not (read(start + 16) & bit):
            return None
        row = ask(read(start + field))
        if read(start + 17) & bit:
            layer = ask(read(start + 8 + field))
            row = bytes(map(max, row, layer))
        shift = read(start + 18)
        return row[-shift:] + row[:-shift] if shift else row
    if field < 16:
        row = ask(q - 8)
        return 0 if row is None else 16 - row.count(0)
    if field == 18:
        return sum(ask(i) for i in range(base + 8, base + 16))
    if field == 19:
        return max(ask(base + 17))

    rows = [row for i in range(base, base + 8) if (row := ask(i)) is not None]
    if not rows:
        return bytes(16)
    columns = zip(*rows)
    if field == 16:
        return bytes(map(max, columns))
    return bytes(sum(v > 0 for v in column) for column in columns)


class _Editor:
    """Materialize complete regions on demand and track their source clips."""

    def __init__(self, initial):
        self.state = list(initial)
        self.missing = object()
        self.out = [self.missing] * _COUNT
        self.users = [set() for _ in range(_CLIPS)]
        self.flags = [0] * _CLIPS
        self.active = bytes(1) + bytes([1]) * 255

    def _clip(self, clip):
        row = self.out[clip]
        if row is self.missing:
            row = bytes(self.state[clip * 16:clip * 16 + 16])
            self.out[clip] = row
            self.flags[clip] = int.from_bytes(row.translate(self.active), "little")
        return row

    def _drop(self, region):
        base = _CLIPS + 20 * region
        if self.out[base] is self.missing:
            return
        self.out[base:base + 20] = [self.missing] * 20
        summary = _SUMMARY + 2 * (region // 8)
        self.out[summary] = self.out[summary + 1] = self.missing

    def _render(self, region):
        start = _NOTES + 19 * region
        state = self.state
        enabled, layers, shift = state[start + 16:start + 19]
        rows = [None] * 8
        hits = [0] * 8
        active = []
        packed = 0
        for track in range(8):
            bit = 1 << track
            if not (enabled & bit):
                continue
            primary = state[start + track]
            self.users[primary].add(region)
            row = self._clip(primary)
            flags = self.flags[primary]
            if layers & bit:
                layer = state[start + 8 + track]
                self.users[layer].add(region)
                row = bytes(map(max, row, self._clip(layer)))
                flags |= self.flags[layer]
            if shift:
                row = row[-shift:] + row[:-shift]
            rows[track] = row
            hits[track] = flags.bit_count()
            active.append(row)
            # Each unrotated byte lane counts at most eight tracks.
            packed += flags
        counts = packed.to_bytes(16, "little")
        if shift:
            counts = counts[-shift:] + counts[:-shift]
        peaks = bytes(map(max, zip(*active))) if active else bytes(16)
        base = _CLIPS + 20 * region
        self.out[base:base + 20] = rows + hits + [peaks, counts, sum(hits), max(counts)]

    def _section(self, section):
        total = peak = 0
        for region in range(8 * section, 8 * section + 8):
            base = _CLIPS + 20 * region
            if self.out[base] is self.missing:
                self._render(region)
            total += self.out[base + 18]
            peak = max(peak, self.out[base + 19])
        pos = _SUMMARY + 2 * section
        self.out[pos], self.out[pos + 1] = total, peak

    def apply(self, edits, requests):
        out, missing = self.out, self.missing
        for i, value in edits.items():
            if self.state[i] == value:
                continue
            if i < _NOTES:
                clip = i // 16
                out[clip] = missing
                # A note edit leaves the placement links intact.
                for region in self.users[clip]:
                    self._drop(region)
            else:
                region, field = divmod(i - _NOTES, 19)
                if field < 18:
                    # Detach old links even if a note already invalidated
                    # this region. The next render attaches the active set.
                    start = i - field
                    for clip in self.state[start:start + 16]:
                        self.users[clip].discard(region)
                self._drop(region)
            self.state[i] = value

        for q in requests:
            if out[q] is missing:
                if q < _CLIPS:
                    self._clip(q)
                elif q < _SUMMARY:
                    self._render((q - _CLIPS) // 20)
                else:
                    self._section((q - _SUMMARY) // 2)
        if not requests:
            return ()
        if len(requests) == 1:
            return (out[requests[0]],)
        return itemgetter(*requests)(out)


def special(initial, count, compute):
    """Direct control for this arrangement schema, with no callback state."""
    return _Editor(initial)


def _page(region, lane, primary, layer, detailed):
    section = region // 8
    totals = _SUMMARY + 2 * section
    ids = [totals, totals + 1]
    for bar in range(8):
        base = _CLIPS + 20 * (8 * section + bar)
        ids.extend(range(base, base + (16 if detailed else 8)))
        ids.extend(range(base + 16, base + 20))
    # The inspector requests its source takes and repeats the selected row.
    selected = _CLIPS + 20 * region
    ids.extend((primary, layer, selected + lane, selected + 8 + lane, selected + 16))
    return tuple(ids)


def cases(seed: int):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    state = []
    for clip in range(_CLIPS):
        for step in range(16):
            hit = step == 4 * (clip % 4) or rng.random() < (0.65 if step % 4 == 0 else 0.18)
            state.append(48 + pick(80) if hit else 0)

    focus = []
    for section in range(24):
        selected = (0, 1, 2, 4, 5, 6)[pick(6)]
        focus.append((section * 8 + selected, 1 + pick(7)))
        for bar in range(8):
            main = list(range(section * 16, section * 16 + 8))
            layers = [c + 8 for c in main]
            if bar in (3, 7):
                main, layers = layers, main
            if bar in (0, 4):
                main[0] = 0  # A common rhythm clip across the arrangement.
            # The final fill uses the full ensemble of alternate takes.
            enabled = 255 if bar in (selected, 7) else 255 ^ (1 << pick(8))
            overlay = 0 if bar == selected else 1 << pick(8)
            state.extend((*main, *layers, enabled, overlay, 0))

    frames = []
    pending = {}
    for revisit in (False, True):
        for section, (region, lane) in enumerate(focus):
            start = _NOTES + 19 * region
            primary = 16 * section + lane
            alternate = primary + 8
            donor = (alternate + 16) % _CLIPS
            # The previous section's take can change while it is off screen.
            edits, pending = pending, {}
            if revisit:
                edits[start + 16] = 255
            layer = donor if revisit else alternate
            frames.append((edits, _page(region, lane, primary, layer, False)))

            edits = {start + 18: 1 + pick(15), primary * 16 + pick(16): 64 + pick(64)}
            if revisit:
                edits[start + lane] = alternate
                edits[start + 17] = 0
                if section % 6 == 0:
                    edits[pick(16)] = 80 + pick(48)
                primary = alternate
            else:
                edits[start + 16] = 255 ^ (1 << lane)
                # Prepare a layered comparison while this row is muted.
                pending = {
                    start + 8 + lane: donor,
                    start + 17: 255,
                    donor * 16 + pick(16): 72 + pick(56),
                }
            frames.append((edits, _page(region, lane, primary, layer, True)))
            if pending and section % 4 == 3:
                frames.append((pending, ()))
                pending = {}
    return {"arrangement-preview": (tuple(state), _COUNT, _compute, frames)}
