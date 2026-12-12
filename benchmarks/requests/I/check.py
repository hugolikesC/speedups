"""Compare conditional queries with direct builds of all source records."""

from html import escape
from workload import cases


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def valid(value):
    if type(value) in (bytes, str):
        return len(value) <= 2048
    return value is None or (type(value) is int and abs(value) <= 10**18)


def editor_build(data):
    titles, paragraphs, published = data[:96], data[96:192], data[192:288]
    includes, refs = data[288:384], data[384:480]
    tips = ["<aside>%s</aside>" % escape(t) for t in data[480:492]]
    links = ['<a href="p%d.html">%s</a>' % (i, escape(t)) if data[492] or published[i]
             else None for i, t in enumerate(titles)]
    menus = ["<nav>%s</nav>" % " ".join(filter(None, links[i:i + 12]))
             for i in range(0, 96, 12)]
    articles = [None] * 96
    pages = [None] * 96
    for i, link in enumerate(links):
        if link is None:
            continue
        parts = ["<h1>", link, "</h1><p>", escape(paragraphs[i]), "</p>"]
        if includes[i] is not None:
            parts.append(tips[includes[i]])
        destination = refs[i]
        if destination is not None and links[destination]:
            parts.extend(("<p>See also ", links[destination], "</p>"))
        articles[i] = "".join(parts)
        pages[i] = menus[i // 12] + articles[i]
    return tips + links + menus + articles + pages


def release_build(data):
    masks, tips, refs = data[324:420], data[420:516], data[516:612]
    channel, language = data[612:]
    source = data[108 * language:108 * (language + 1)]
    resolved = [data[i] if word is None else word for i, word in enumerate(source)]
    labels = [resolved[i] if channel & mask else None for i, mask in enumerate(masks)]
    records, flags = [None] * 96, [None] * 96
    for i, label in enumerate(labels):
        if label is None:
            continue
        parts = [label]
        issues = 1 if source[i] is None else 0
        if tips[i] is not None:
            k = 96 + tips[i]
            if source[k] is None:
                issues += 2
            if resolved[k]:
                parts.append(resolved[k])
        if refs[i] is not None:
            target = labels[refs[i]]
            if target is None:
                issues += 4
            else:
                parts.append(target)
        records[i] = " ".join(parts).casefold().encode("utf-8")
        flags[i] = issues
    return resolved + labels + records + flags


class Frame:
    """Fresh memo for one frame. Include cached children's heights on every path."""

    def __init__(self, data, compute, expected):
        self.data = data
        self.compute = compute
        self.expected = expected
        self.memo = {}
        self.height = {}

    def read(self, i):
        require(type(i) is int and 0 <= i < len(self.data), "input index")
        return self.data[i]

    def visit(self, q):
        require(type(q) is int and 0 <= q < len(self.expected), "question index")
        if q not in self.memo:
            height = 1

            def ask(p):
                nonlocal height
                require(type(p) is int and 0 <= p < q, "descending calls")
                value = self.visit(p)
                height = max(height, 1 + self.height[p])
                return value

            actual = self.compute(q, self.read, ask)
            wanted = self.expected[q]
            require(valid(actual) and type(actual) is type(wanted) and actual == wanted,
                    f"wrong answer for question {q}")
            require(height <= 24, "path depth")
            self.memo[q] = actual
            self.height[q] = height
        return self.memo[q]


def replay(sample, build):
    require(type(sample) is tuple and len(sample) == 4, "sample")
    initial, count, compute, frames = sample
    require(type(initial) is tuple and 60 <= len(initial) <= 800 and all(map(valid, initial)),
            "initial data")
    require(type(count) is int and 150 <= count <= 2000 and callable(compute), "questions")
    require(type(frames) is list and 60 <= len(frames) <= 160, "frame count")
    data = list(initial)
    answers, seen = [], set()
    requests = visits = depth = 0
    for pair in frames:
        require(type(pair) is tuple and len(pair) == 2, "frame")
        edits, wanted = pair
        require(type(edits) is dict and type(wanted) is tuple and len(wanted) <= 200, "batch")
        for i, value in edits.items():
            require(type(i) is int and 0 <= i < len(data) and valid(value), "edit")
            data[i] = value
        expected = build(data)
        require(len(expected) == count, "question layout")
        frame = Frame(data, compute, expected)
        answers.append(tuple(frame.visit(q) for q in wanted))
        requests += len(wanted)
        visits += len(frame.memo)
        seen.update(frame.memo)
        depth = max(depth, max(frame.height.values(), default=0))
    require(2000 <= requests <= 20000 and len(seen) == count, "request coverage")
    return answers, (len(frames), requests, visits, depth)


def examples(samples):
    # Two includes start equal. A saved edit changes only the newly selected tip.
    initial, _, compute, _ = samples["editor-preview"]
    data = list(initial)
    data[192:194] = [1, 0]
    data[288], data[384], data[492] = 0, 1, 0
    data[480] = data[481] = "One"
    first = Frame(data, compute, editor_build(data)).visit(212)
    data[288] = 1
    require(Frame(data, compute, editor_build(data)).visit(212) == first, "equal tips")
    data[481] = "<Two> & more"
    data[1] = "Private topic"
    changed = Frame(data, compute, editor_build(data)).visit(212)
    require("&lt;Two&gt; &amp; more" in changed and "Private topic" not in changed, "hidden link")
    data[193] = 1
    require("Private topic" in Frame(data, compute, editor_build(data)).visit(212), "publication")

    initial, _, compute, _ = samples["release-matrix"]
    data = list(initial)
    data[612:] = [1, 1]
    data[324:326] = [1, 2]
    data[420], data[516] = 0, 1
    data[0], data[96], data[108], data[204] = "Start", "Tip", None, None

    def expect(record, flags):
        frame = Frame(data, compute, release_build(data))
        require((frame.visit(204), frame.visit(300)) == (record, flags), "fallback or channel")

    expect(b"start tip", 7)
    data[108] = "Start"
    expect(b"start tip", 6)
    data[0], data[204] = "Changed", ""
    expect(b"start", 4)
    data[325], data[109] = 1, "Next"
    expect(b"start next", 0)
    data[612] = 2
    expect(None, None)


def main():
    builds = {"editor-preview": editor_build, "release-matrix": release_build}
    draws = {seed: cases(seed) for seed in (1, 2)}
    print("seed case frames requests visits depth")
    for seed, samples in draws.items():
        require(type(samples) is dict and samples.keys() == builds.keys(), "applications")
        examples(samples)
        other = cases(seed)
        for name, build in builds.items():
            sample, again = samples[name], other[name]
            require(sample[:2] == again[:2] and sample[3] == again[3], "deterministic inputs")
            result = replay(sample, build)
            require(result == replay(again, build), "deterministic outputs")
            print(seed, name, *result[1])


if __name__ == "__main__":
    main()
