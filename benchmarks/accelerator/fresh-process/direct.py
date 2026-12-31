"""Plain direct answers, independent of the candidates and the wire format."""


def rect(rows, requests):
    out = []
    for l, r, low, high in requests:
        count = weight = 0
        if low < high:
            for i in range(l, r):
                key, value = rows[i]
                if low <= key < high:
                    count += 1
                    weight += value
        out.append((count, weight))
    return tuple(out)


def text(data, requests):
    out = []
    for l, r, word in requests:
        count = 0
        while True:
            i = data.find(word, l, r)
            if i < 0:
                break
            count += 1
            l = i + 1
        out.append(count)
    return tuple(out)


def reach(graph, requests):
    out = []
    for s, t in requests:
        seen = {s}
        stack = [s]
        while stack and t not in seen:
            for v in graph[stack.pop()]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        out.append(t in seen)
    return tuple(out)


def span(values, requests):
    out = []
    for l, r in requests:
        w = values[l:r]
        out.append((min(w), max(w), sum(w)) if w else (None, None, 0))
    return tuple(out)


SOLVE = dict(rect=rect, text=text, span=span, reach=reach)
