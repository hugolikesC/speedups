"""Interactive export queue for a catalogue of artwork."""

from random import Random

N = 1024  # assets per lane
FILES, VARIANTS = 2 * N, 4 * N
ALT, STYLE, SAVED = FILES, FILES + VARIANTS, FILES + 2 * VARIANTS
RECIPE, TOOL = FILES + 3 * VARIANTS, FILES + 3 * VARIANTS + 32
SELECT = FILES + 32
NEED, STATE, PACKAGE = SELECT + VARIANTS, SELECT + 2 * VARIANTS, SELECT + 3 * VARIANTS
COUNT = PACKAGE + N


def _compute(q, read, ask):
    if q < FILES:
        rev = read(q)
        return None if rev is None else (rev << 11) | q
    if q < SELECT:
        p = q - FILES
        rev = read(RECIPE + p)
        if rev is None:
            return None
        return (read(TOOL + p // 8) << 17) | (rev << 5) | p
    if q < NEED:
        v = q - SELECT
        alt = read(ALT + v)
        if alt is not None:
            preferred = ask(N + alt)
            if preferred is not None:
                return preferred
        return ask(v % N)
    if q < STATE:
        v = q - NEED
        profile = ask(FILES + 8 * (v // N) + read(STYLE + v))
        if profile is None:
            return None
        source = ask(SELECT + v)
        return None if source is None else (profile << 31) | source
    if q < PACKAGE:
        v = q - STATE
        wanted = ask(NEED + v)
        return None if wanted is None else int(read(SAVED + v) != wanted)
    asset, mask = q - PACKAGE, 0
    for lane in range(4):
        status = ask(STATE + lane * N + asset)
        if status is None:
            return None
        mask |= status << lane
    return mask


class _Planner:
    def __init__(self, initial):
        self.data = list(initial)
        self.cache = [Ellipsis] * COUNT
        self.users = [set() for _ in range(N)]
        for v, ref in enumerate(initial[ALT:STYLE]):
            if ref is not None:
                self.users[ref].add(v)
        for i, rev in enumerate(initial[:FILES]):
            self.cache[i] = None if rev is None else (rev << 11) | i
        for lane in range(4):
            self._profiles(lane)

    def _profiles(self, lane):
        tool = self.data[TOOL + lane] << 17
        for p in range(8 * lane, 8 * lane + 8):
            rev = self.data[RECIPE + p]
            self.cache[FILES + p] = None if rev is None else tool | (rev << 5) | p

    def _expire(self, v):
        c = self.cache
        c[SELECT + v] = c[NEED + v] = c[STATE + v] = c[PACKAGE + v % N] = Ellipsis

    def _update(self, edits):
        d, c = self.data, self.cache
        lanes = set()
        for i, new in edits.items():
            old = d[i]
            if old == new:
                continue
            d[i] = new
            if i < FILES:
                c[i] = None if new is None else (new << 11) | i
                # Originals may be fallback sources. Missing alternates still have users.
                targets = range(i, VARIANTS, N) if i < N else self.users[i - N]
                for v in targets:
                    self._expire(v)
            elif i < STYLE:
                v = i - ALT
                if old is not None:
                    self.users[old].remove(v)
                if new is not None:
                    self.users[new].add(v)
                self._expire(v)
            elif i < SAVED:
                self._expire(i - STYLE)
            elif i < RECIPE:
                v = i - SAVED
                wanted = c[NEED + v]
                if wanted is not Ellipsis and wanted is not None:
                    state = int(wanted != new)
                    if state != c[STATE + v]:
                        c[STATE + v] = state
                        # Only one bit changed. A blocked package stays blocked.
                        package = PACKAGE + v % N
                        if type(c[package]) is int:
                            c[package] ^= 1 << (v // N)
            else:
                lanes.add((i - RECIPE) // 8 if i < TOOL else i - TOOL)
        if lanes:
            # Coalesce shared changes and invalidate whole lanes in slices.
            blank = [Ellipsis] * N
            for lane in lanes:
                self._profiles(lane)
                start = lane * N
                for base in (NEED + start, STATE + start):
                    c[base:base + N] = blank
            c[PACKAGE:] = blank

    def _variant(self, v):
        d, c = self.data, self.cache
        ref = d[ALT + v]
        stamp = None if ref is None else c[N + ref]
        if stamp is None:
            stamp = c[v % N]
        profile = c[FILES + 8 * (v // N) + d[STYLE + v]]
        c[SELECT + v] = stamp
        if stamp is None or profile is None:
            c[NEED + v] = c[STATE + v] = None
        else:
            wanted = (profile << 31) | stamp
            c[NEED + v] = wanted
            c[STATE + v] = int(wanted != d[SAVED + v])
        return c[STATE + v]

    def apply(self, edits, requests):
        if edits:
            self._update(edits)
        c, results = self.cache, []
        for q in requests:
            if c[q] is Ellipsis:
                if q < PACKAGE:
                    self._variant((q - SELECT) % VARIANTS)
                else:
                    asset, mask = q - PACKAGE, 0
                    for lane in range(4):
                        v = lane * N + asset
                        state = c[STATE + v]
                        if state is Ellipsis:
                            state = self._variant(v)
                        if state is None:
                            mask = None
                            break
                        mask |= state << lane
                    c[q] = mask
            results.append(c[q])
        return tuple(results)


def special(initial, count, compute):
    return _Planner(initial)


def _snapshot(data, q):
    return _compute(q, data.__getitem__, lambda p: _snapshot(data, p))


def _view(assets, *columns):
    ids = []
    for a in assets:
        ids.append(PACKAGE + a)
        for lane in range(4):
            ids.extend(col + lane * N + a for col in columns)
    return tuple(ids)


def cases(seed: int) -> dict[str, tuple]:
    unit = Random(seed).random

    def pick(n):
        return int(unit() * n)

    def shuffle():
        order = list(range(N))
        for i in range(N - 1, 0, -1):
            j = pick(i + 1)
            order[i], order[j] = order[j], order[i]
        return order

    # Thumbnails have individually approved art. Banners often share a family
    # shot. Detail views can reuse the approved crop. Print uses originals.
    art, queue = shuffle(), shuffle()
    refs = art + [art[a - a % 4] if pick(4) else None for a in range(N)]
    refs += [art[a] if pick(5) == 0 else None for a in range(N)] + [None] * N
    archive = [1 + pick(50000) for _ in range(N)]
    data = [1 + pick(50000) for _ in range(N)]
    data += [rev if pick(7) else None for rev in archive]
    data += refs + [pick(8) for _ in refs] + [None] * VARIANTS
    data += [1 + pick(500) for _ in range(32)] + [1 + pick(50) for _ in range(4)]
    for v in range(VARIANTS):
        if pick(10):
            data[SAVED + v] = _snapshot(data, NEED + v)
    for a in queue[::8]:  # New master files arrived after the previous build.
        data[a] += 1
    initial, frames = tuple(data), []

    def emit(edits, queries):
        for i, value in edits.items():
            data[i] = value
        frames.append((edits, queries))

    def completions(assets):
        done = {}
        for a in assets:
            for v in range(a, VARIANTS, N):
                wanted = _snapshot(data, NEED + v)
                if wanted is not None and data[SAVED + v] != wanted:
                    done[SAVED + v] = wanted
        return done

    for turn in range(N // 32):
        start = 32 * turn
        page = queue[start:start + 32]
        a, b, c, d, e, f = page[:6]
        emit({}, _view(page, STATE) + (a, FILES + data[STYLE + a], PACKAGE + a))
        pending = completions(page[:4])
        ref = art[b]
        emit({a: data[a] + 1, N + ref: archive[ref] if data[N + ref] is None else None,
              STYLE + N + c: (data[STYLE + N + c] + 1) % 8,
              ALT + 2 * N + d: art[d] if data[ALT + 2 * N + d] is None else None},
             _view(page[:16], STATE, NEED))

        # Old jobs finish after the local edits. Occasional shared changes
        # affect cards well beyond the currently visible page.
        restore = {}
        lane = pick(4)
        recipe = RECIPE + 8 * lane + data[STYLE + lane * N + f]
        if turn % 4 == 1:
            pending[recipe] = data[recipe] + 1
        elif turn % 8 == 4:
            restore[recipe], pending[recipe] = data[recipe], None
        elif turn in (10, 26):
            pending[TOOL + lane] = data[TOOL + lane] + 1
        if turn % 5 == 2:
            restore[e], pending[e] = data[e], None
        emit(pending, () if turn % 11 == 4 else _view(page[:8], SELECT, NEED, STATE))

        restore.update(completions(page[:8]))
        previous = max(0, start - 32 * (1 + pick(5)))
        emit(restore, _view(page[:16] + queue[previous + 16:previous + 32], STATE))

    return {"asset-build-plan": (initial, COUNT, _compute, frames)}
