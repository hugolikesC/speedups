"""Exact frame summaries using repeated templates and application-specific seams."""

from itertools import accumulate


def _tile(data):
    # Probe a short signature beyond the border. This is only a proposal.
    if len(data) < 768:
        return None
    next_at = data.find(data[48:56], 49, 1080)
    if next_at < 0:
        return None
    width = next_at - 48
    copies = (len(data) - 96) // width
    if copies < 4:
        return None
    return data[48:next_at], width, copies


def _motion(frames):
    velocity = position = 0
    result = []
    for data in frames:
        n = len(data)
        plan = _tile(data)
        if plan is not None and data.startswith(plan[0] * plan[2], 48):
            unit, width, copies = plan
            left = data[:48]
            right = data[48 + width * copies:]
            head = sum(left)
            body = sum(unit)
            total = head + copies * body + sum(right)
            # In the joined edges every left sample loses one weight per
            # removed byte. Each unit also contributes to all later samples.
            moment = (sum(accumulate(left + right)) + width * copies * head
                      + copies * sum(accumulate(unit))
                      + (copies * len(right) + width * copies * (copies - 1) // 2) * body)
        else:
            total = sum(data)
            moment = sum(accumulate(data))
        position += velocity * n + moment - 64 * n * (n + 1)
        velocity += total - 128 * n
        result.append((velocity, position))
    return tuple(result)


def _strip(data):
    plan = _tile(data)
    if plan is not None:
        unit, width, copies = plan
        end = 48 + width * copies
        if data.startswith(unit * copies, 48):
            rest = data[:48] + data[end:]
        else:
            # Find the first unequal tile. Prefix equality is monotone.
            lo, hi = 0, copies
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if data.startswith(unit * (mid - lo), 48 + lo * width):
                    lo = mid
                else:
                    hi = mid
            # A palette ignores order. Count the whole exception explicitly.
            if not data.startswith(unit * (copies - hi), 48 + hi * width):
                return tuple(map(data.count, range(16)))
            rest = data[:48] + data[48 + lo * width:48 + hi * width] + data[end:]
            copies -= 1
        return tuple(copies * unit.count(i) + rest.count(i) for i in range(16))
    return tuple(map(data.count, range(16)))


def _lines(frames):
    breaks = column = longest = 0
    results = []
    for data in frames:
        begin = data.find(b"\n") + 1
        if not begin:
            column += len(data)
            longest = max(longest, column)
        else:
            end = data.rfind(b"\n") + 1
            longest = max(longest, column + begin - 1)
            column = len(data) - end
            breaks += 1
            if end > begin:
                # Between the first and last LF there are only complete
                # lines. Use one whole template only if it tiles exactly.
                body = data[begin:end]
                copies = 1
                if len(body) >= 256:
                    width = body.find(body[:8], 1, 1032)
                    if width > 0 and len(body) % width == 0:
                        q = len(body) // width
                        unit = body[:width]
                        if q >= 3 and unit * q == body:
                            body, copies = unit, q
                lines = body.split(b"\n")
                breaks += copies * (len(lines) - 1)
                longest = max(longest, max(map(len, lines)))
            longest = max(longest, column)
        results.append((breaks, column, longest))
    return tuple(results)


def competitor(payload):
    kind, frames = payload
    if kind == "motion":
        return _motion(frames)
    if kind == "palette":
        return tuple(map(_strip, frames))
    return _lines(frames)
