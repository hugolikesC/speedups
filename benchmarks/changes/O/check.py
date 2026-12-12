"""Replay both journals with direct evaluation and independent reference views."""

from argparse import ArgumentParser
from statistics import median
from time import process_time_ns

if __package__:
    from .cases import cases
else:
    from cases import cases


_ENTITIES = str.maketrans({"<": "&lt;", ">": "&gt;", "&": "&amp;",
                           '"': "&quot;", "'": "&#x27;"})


def guide(request, state):
    def field(path, default=""):
        value = state.get(path)
        return value if type(value) is str else default

    def quoted(path):
        return field(path).translate(_ENTITIES)

    page = f"page/{request}/"
    area = "area/" + field(page + "area", "general") + "/"
    section = area + ("draft/" if field(area + "revision") == "draft" else "live/")
    notice = quoted(section + "notice")
    if notice:
        notice = f'<p><strong>{quoted("notice-label")}</strong> {notice}</p>'
    title = quoted(page + "title")
    return ("<title>{} | {}</title><article><h1>{}</h1><p>{}</p>"
            "<aside><h2>{}</h2><p>{}</p>{}</aside></article>").format(
                title, quoted("site"), title, quoted(page + "body"),
                quoted(area + "name"), quoted(section + "hours"), notice)


def catalog(request, state):
    parts = request.split("/")
    if len(parts) != 2 or not all(parts):
        return None
    locale, name = parts
    parent = state.get("base/" + locale)
    sources = [locale]
    if type(parent) is str and parent:
        sources.append(parent)
    sources.append("default")
    for source in sources:
        text = state.get(f"text/{source}/{name}")
        if type(text) is str:
            n = state.get("count/" + name)
            digits = str(n) if type(n) is int and n in range(1000000) else "?"
            return digits.join(text.split("{count}"))
    return None


def direct(evaluate, initial, frames):
    state = initial.copy()
    read = state.get
    results = []
    for delta, requests in frames:
        for key, value in delta.items():
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        results.append([evaluate(request, read) for request in requests])
    return results


def trace(evaluate, request, state):
    seen = []

    def read(key):
        assert type(key) is str
        seen.append(key)
        return state.get(key)

    return evaluate(request, read), seen


def check_includes(evaluate, initial, frames, results):
    assert results[0] == results[1] == results[2]
    assert results[3] == results[6] == results[7]
    assert results[4] == results[5]
    for i in (3, 4, 6):
        assert sum(a != b for a, b in zip(results[i - 1], results[i])) == 4
    state = initial.copy()
    reads = []
    for delta, _ in frames[:8]:
        state = {k: v for k, v in (state | delta).items() if v is not None}
        _, keys = trace(evaluate, "walk-1", state)
        assert keys.count("page/walk-1/title") == 2
        reads.append(keys)
    assert "area/Pond/live/hours" in reads[0] and "area/Pond/live/hours" not in reads[1]
    assert "area/Pond/draft/hours" in reads[1]
    assert "notice-label" not in reads[3] and "notice-label" in reads[4]
    assert "notice-label" not in reads[6]
    weird = {"page/a/title": """<&"'>""", "page/a/area": 2,
             "area/general/live/notice": "Use <east>", "site": b"draft"}
    assert evaluate("a", weird.get) == guide("a", weird)


def check_catalog(evaluate, frames, results):
    assert sum(not ids for _, ids in frames) == 8
    assert sum(len(ids) - len(set(ids)) for _, ids in frames) == 40
    assert any(x is None for row in results for x in row)
    assert any(x == "" for row in results for x in row)
    state = {"text/default/x": "Base", "text/fr/x": "{count} + {count}",
             "base/fr-BE": "fr", "count/x": 0}
    key = "text/fr-BE/x"
    for value, expected in ((b"pending", "0 + 0"), ("", ""), (1, "0 + 0"), ("A", "A")):
        state[key] = value
        actual, reads = trace(evaluate, "fr-BE/x", state)
        assert actual == expected
        assert ("count/x" in reads) == (type(value) is not str)
    del state[key]
    for n in (-1, 999999, 1000000, "3", b"4"):
        state["count/x"] = n
        assert evaluate("fr-BE/x", state.get) == catalog("fr-BE/x", state)
    state["base/fr-BE"] = "fr-BE"
    assert evaluate("fr-BE/x", state.get) == "Base"
    for bad in ("", "/", "/x", "x/", "x/y/z"):
        assert trace(evaluate, bad, state) == (None, [])


def check(seed, timings):
    streams = list(cases(seed))
    assert [case[0] for case in streams] == ["o-includes", "o-catalog"]
    for (name, evaluate, initial, frames), oracle in zip(streams, (guide, catalog)):
        assert type(initial) is dict and type(frames) is list
        assert all(type(k) is str and type(v) in (str, bytes, int) for k, v in initial.items())
        results = direct(evaluate, initial, iter(frames))
        assert len(results) == len(frames)
        state = initial
        previous = {}
        changes = returns = 0
        for (delta, requests), answers in zip(frames, results):
            assert type(delta) is dict and type(requests) is list
            assert all(type(k) is str and (v is None or type(v) in (str, bytes, int))
                       for k, v in delta.items())
            assert all(type(x) is str for x in requests)
            state = {k: v for k, v in (state | delta).items() if v is not None}
            expected = [oracle(request, state) for request in requests]
            assert answers == expected
            assert all(type(a) is type(b) for a, b in zip(answers, expected))
            for request, value in dict(zip(requests, answers)).items():
                if request in previous:
                    returns += 1
                    changes += previous[request] != value
                previous[request] = value
        if oracle is guide:
            check_includes(evaluate, initial, frames, results)
        else:
            check_catalog(evaluate, frames, results)
        print(name, len(frames), "frames,", sum(map(len, results)), "requests")
        print(f"  Changed outputs on returning IDs {changes}/{returns}")
        if timings:
            samples = []
            for _ in range(7):
                start = process_time_ns()
                trial = direct(evaluate, initial, iter(frames))
                samples.append(process_time_ns() - start)
                assert trial == results
                del trial
            print(f"  Median direct CPU time {median(samples) / 1e6:.3f} ms")
    assert list(cases(seed)) == streams


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=41)
    parser.add_argument("--timings", action="store_true")
    args = parser.parse_args()
    check(args.seed, args.timings)
