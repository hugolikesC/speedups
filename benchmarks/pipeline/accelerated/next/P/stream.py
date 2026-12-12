"""Complete JSON reports for a build farm and a parameterized test run."""
from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random
from struct import calcsize


class _Board:
    """Fixed-width uppercase ASCII codes, one per immutable label."""

    def __init__(self, names, width):
        order = sorted(range(len(names)), key=names.__getitem__)
        self.permute = None if order == list(range(len(names))) else itemgetter(*order)
        labels = [encode_basestring_ascii(names[i]) for i in order]
        self.previous = self.reply = None
        self.width = width
        self.pattern = None

        # With K bytes in each quoted label the first code starts at K+4.
        # Each subsequent code is K+width+6 bytes further into the reply.
        k = len(labels[0])
        pitch = k + width + 6
        if (any(len(label) != k for label in labels) or pitch % width or
                (width == 4 and calcsize("I") != 4)):
            # Nonuniform label layouts still use one pre-escaped template.
            rows = ['[' + label.replace("%", "%%") + ',"%s"]' for label in labels]
            self.pattern = "[" + ",".join(rows) + "]\n"
            return

        blank = " " * width
        rows = ['[' + label + ',"' + blank + '"]' for label in labels]
        self.buffer = bytearray("[" + ",".join(rows) + "]\n", "ascii")
        if width == 1:
            self.positions = slice(k + 4, None, pitch)
        else:
            # Skip the four closing bytes. Source and destination use the
            # same native format only to copy four bytes as a unit.
            words = memoryview(self.buffer)[k + 4:-4].cast("I")
            self.positions = words[::pitch // 4]

    def encode(self, values):
        if values == self.previous:
            return self.reply
        ordered = values if self.permute is None else self.permute(values)
        if self.pattern is not None:
            reply = (self.pattern % ordered).encode("ascii")
        else:
            codes = "".join(ordered).encode("ascii")
            if self.width == 1:
                self.buffer[self.positions] = codes
            else:
                self.positions[:] = memoryview(codes).cast("I")
            reply = bytes(self.buffer)
        self.previous, self.reply = values, reply
        return reply


def _phase_writer(names):
    return _Board(names, 1)


def _test_writer(names):
    return _Board(names, 4)


def _job(pick):
    phases = "C" + "B" * pick(1, 3)
    if pick(1, 12) == 1:
        phases += "F"
    else:
        phases += "T" * pick(1, 4)
        phases += "F" if pick(1, 10) == 1 else "UP"
    return phases + "I" * pick(0, 2)


def _farm(pick):
    # A one-hour observation begins partway through each runner's current job.
    names = tuple(f"pool-{p:02d}/runner-{r:02d}" for p in range(1, 9) for r in range(1, 17))
    traces = []
    for _ in names:
        job = _job(pick)
        trace = job[pick(0, len(job) - 1):]
        while len(trace) < 120:
            trace += _job(pick)
        traces.append(trace[:120])
    return names, list(zip(*traces)), _phase_writer


def _suite(pick):
    # One worker per locale, with one quarantined fixture in each queue.
    locales = (("de-DE", "ü"), ("es-ES", "ñ"), ("fr-FR", "é"), ("ja-JP", "月"),
               ("ko-KR", "한"), ("pl-PL", "ł"), ("sv-SE", "å"), ("tr-TR", "ğ"))
    names, jobs = [], []
    for locale, glyph in locales:
        clock, quarantine = pick(1, 4), pick(1, 24)
        for number in range(1, 25):
            names.append(f'test_parse[locale="{locale}",path="cases\\{glyph}\\{number:02d}.json"]')
            if number == quarantine:
                jobs.append((clock, clock, "SKIP"))
            else:
                finish = clock + pick(3, 6)
                jobs.append((clock, finish, "FAIL" if pick(1, 20) == 1 else "PASS"))
                clock = finish

    last = max(stop for _, stop, _ in jobs)
    frames = [tuple("WAIT" if t < start else "BUSY" if t < stop else result
                    for start, stop, result in jobs) for t in range(last + 1)]
    return tuple(names), frames, _test_writer


def cases(seed: int) -> dict[str, tuple]:
    rng = Random(seed)

    def pick(low, high):
        return low + int(rng.random() * (high - low + 1))

    return {"runner-phases": _farm(pick), "localized-tests": _suite(pick)}
