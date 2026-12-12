"""Reference bytes, workflow invariants and adversarial serialization cases."""

import json
import re
from xml.etree import ElementTree

from stream import cases


def reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True,
                       allow_nan=False, separators=(",", ":")) + "\n").encode("ascii")


def compare(names, frames, factory):
    assert type(names) is tuple and 4 <= len(set(names)) == len(names) <= 800
    assert all(type(k) is str and len(k) <= 2048 for k in names)
    assert type(frames) is list and callable(factory)
    expected = [reference(names, values) for values in frames]
    forward, reverse = factory(names), factory(names)
    saved = []
    for i, values in enumerate(frames):
        assert type(values) is tuple and len(values) == len(names)
        assert all(x is None or (type(x) is str and len(x) <= 2048) for x in values)
        wire = forward.encode(values)
        assert type(wire) is bytes and wire == expected[i]
        saved.append(wire)
        other = reverse.encode(frames[-i - 1])
        assert type(other) is bytes and other == expected[-i - 1]
    assert saved == expected
    return sum(map(len, saved))


def builds(names, frames):
    assert len(names) == 192 and len(frames) == 108
    assert all(re.fullmatch("[a-z]{2}-[A-Z]{2}/[a-z]{4}", key) for key in names)
    paths = set()
    for i in range(0, len(frames), 6):
        jobs = {}
        for key, path in zip(names, zip(*frames[i:i + 6]), strict=True):
            assert all(len(value) == 1 for value in path)
            paths.add("".join(path))
            lang, module = key.split("/")
            if path[0] == "Q":
                jobs.setdefault(module, set()).add(lang)
        assert 10 <= len(jobs) <= 16 and all(len(langs) == 12 for langs in jobs.values())
    assert paths == {"SSSSSS", "QMUUUU", "QMVXXX", "QMVHEE", "QMVHCP"}


def reviews(names, frames):
    assert len(names) == 48 and len(frames) == 85
    sources = {}
    for row in frames:
        for key, message in zip(names, row):
            if message is None:
                continue
            resource, language = key.split("/")
            note, source, target = ElementTree.fromstring("<root>" + message + "</root>")
            assert (note.tag, source.tag, target.tag) == ("p", "pre", "pre")
            assert note.get("lang") == target.get("lang") == language
            assert source.get("lang") == "en" and len(source) == len(target) == 0
            assert sources.setdefault(resource, source.text) == source.text
            token = note.findtext("code")
            assert re.fullmatch(r"\{[a-z]+\}", token)
            assert source.text.count(token) == 1 and token not in target.text
    assert len(sources) == 12

    for i in range(0, len(frames) - 1, 7):
        window = frames[i:i + 8]
        changes = [{k for k, (x, y) in enumerate(zip(a, b)) if x != y}
                   for a, b in zip(window, window[1:])]
        assert list(map(len, changes)) == [6, 1, 1, 1, 1, 1, 0]
        batch = changes[0]
        assert len({names[k].split("/")[1] for k in batch}) == 1
        assert all(window[1][k] is not None for k in batch)
        assert changes[1] == changes[2] and changes[1] <= batch
        fixed = set.union(*changes[2:6])
        assert len(fixed) == 4 and fixed <= batch
        assert all(window[-1][k] is None for k in fixed)
        assert all(window[-1][k] is not None for k in batch - fixed)


def edges(phase, issue):
    # Equal escaped widths despite different input lengths, then irregular keys.
    uniform = ("漢", "abcdef", "\0", "é", "\ud800", "☀")
    varied = ("", '"', "😀", "\\", "\n", "a\u0301", "á", "\udc00",
              "\ud800\udc00", "\U00010000", "本" * 2048)
    for names in (uniform, varied, tuple(f"job/{i:03d}" for i in reversed(range(800)))):
        a = tuple(chr(65 + i % 26) for i in range(len(names)))
        b = tuple(reversed(a))
        compare(names, [a, b, b, ("Z",) * len(a), a], phase)
        values = (None, "", "null", "NULL", "<b>&amp;</b>", '"\\\t\n', "é", "\ud800")
        x = tuple(values[i % len(values)] for i in range(len(names)))
        y = x[:-1] + ("💬" * 2048,)
        fresh = tuple((v + "!")[:-1] if v is not None else None for v in y)
        compare(names, [x, y, fresh, (None,) * len(x), x[::-1], x], issue)


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    for seed in (1, 2):
        samples = cases(seed)
        checks = {"catalogue-build-phases": builds, "placeholder-review": reviews}
        assert type(samples) is dict and list(samples) == list(checks)
        for name, sample in samples.items():
            assert type(sample) is tuple and len(sample) == 3
            names, frames, factory = sample
            assert 40 <= len(frames) <= 200 and 1000 <= len(names) * len(frames) <= 30000
            size = compare(names, frames, factory)
            assert size < 4 * 1024**2
            checks[name](names, frames)
            changes = sum(x != y for a, b in zip(frames, frames[1:]) for x, y in zip(a, b))
            print(seed, name, size, "bytes,", changes, "field changes")
        edges(*(sample[2] for sample in samples.values()))


if __name__ == "__main__":
    main()
