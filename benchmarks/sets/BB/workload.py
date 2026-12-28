"""Select six preview frames from refreshed camera bursts."""

from random import Random


_CAMERAS = 48
_FRAMES = 64


def _burst(draw):
    nominal = 10 + int(81 * draw())
    return tuple(nominal + int(21 * draw()) - 10 for _ in range(_FRAMES))


def _refresh(draw, count):
    cameras = list(range(_CAMERAS))
    updates = []
    for i in range(count):
        j = i + int((_CAMERAS - i) * draw())
        cameras[i], cameras[j] = cameras[j], cameras[i]
        updates.extend(enumerate(_burst(draw), cameras[i] * _FRAMES))
    return tuple(updates)


def cases(seed):
    draw = Random(seed).random
    initial = tuple(s for _ in range(_CAMERAS) for s in _burst(draw))
    requests = []
    for _ in range(4):
        poll = int(18 * draw())
        sync = (poll + 1 + int(17 * draw())) % 18
        for tick in range(18):
            if tick == poll:
                requests.append(())
            else:
                count = _CAMERAS if tick == sync else 20 + int(11 * draw())
                requests.append(_refresh(draw, count))
    return {"camera-frames": ((initial, 6), requests)}


def _leaders(scores, k):
    # Quantized grades often put the whole preview within a few levels.
    peak = max(scores)
    picked = []
    for grade in range(peak, peak - 4, -1):
        start = 0
        while True:
            try:
                index = scores.index(grade, start)
            except ValueError:
                break
            picked.append(index)
            if len(picked) == k:
                return tuple(picked)
            start = index + 1

    # Arbitrary replacements can spread the leaders across distant grades.
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    return tuple(order[:k])


class _Preview:
    __slots__ = ("scores", "k", "answer")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.answer = None

    def apply(self, request):
        if request or self.answer is None:
            scores = self.scores
            for index, grade in request:
                scores[index] = grade
            self.answer = _leaders(scores, self.k)
        return self.answer


def special(spec):
    return _Preview(*spec)
