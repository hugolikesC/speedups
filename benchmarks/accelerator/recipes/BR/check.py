"""Check complete preview boards, including revisions that only change fields."""

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for part in value:
            immutable(part)
    else:
        assert type(value) in (int, str, bytes, bool, type(None))


def verify(reply, expected):
    assert type(reply) is tuple and len(reply) == len(expected)
    for board in reply:
        assert type(board) is tuple and len(board) == 6
        for entry in board:
            assert type(entry) is tuple and len(entry) == 2
            name, plan = entry
            assert type(name) is str and name in example.LAYERS
            assert type(plan) is tuple and len(plan) == 3
            action, across, down = plan
            assert type(action) is str and action in ("hold", "ready", "render")
            assert type(across) is type(down) is int
        assert len({name for name, _ in board}) == 6
    assert reply == expected
    assert len(repr(reply).encode()) < 1 << 20


def hand_case():
    fields = {"tile": 512}
    for name in example.LAYERS:
        fields[name] = (1, 512, 512)
        fields["preview_" + name] = 1
    fields["sky"] = fields["clouds"] = (2, 1025, 512)
    fields["water"] = None
    fields["preview_water"] = 0
    fields["pier"] = (2, 511, 513)
    # The extra digit-led, differently cased and underscored tokens do not count.
    a = b"sky water\xffsky water,clouds+haze\npier boats 9pier SKY pier_low"
    b = a + b"\ncrane crane crane"
    frames = (
        (a, ()),
        (a, (("preview_sky", 2), ("crane", (3, 600, 1024)))),
        (b, (("tile", 256),)),
        (b, (("preview_crane", 3), ("water", (2, 512, 512)))),
        (a, (("tile", 512), ("preview_clouds", 2))),
        (a, (("sky", None), ("preview_water", 2))),
        (a, (("sky", (3, 1024, 512)), ("preview_pier", 2))),
        (b, (("preview_sky", 3),)),
    )
    normal = ("sky", "water", "clouds", "haze", "pier", "boats")
    extra = ("crane", "sky", "water", "clouds", "haze", "pier")
    hold, ready = ("hold", 0, 0), ("ready", 0, 0)

    def grid(x, y):
        return "render", x, y

    expected = (
        tuple(zip(normal, (grid(3, 1), hold, grid(3, 1), ready, grid(1, 2), ready))),
        tuple(zip(normal, (ready, hold, grid(3, 1), ready, grid(1, 2), ready))),
        tuple(zip(extra, (grid(3, 4), ready, hold, grid(5, 2), ready, grid(2, 3)))),
        tuple(zip(extra, (ready, ready, grid(2, 2), grid(5, 2), ready, grid(2, 3)))),
        tuple(zip(normal, (ready, grid(1, 1), ready, ready, grid(1, 2), ready))),
        tuple(zip(normal, (hold, ready, ready, ready, grid(1, 2), ready))),
        tuple(zip(normal, (grid(2, 1), ready, ready, ready, ready, ready))),
        tuple(zip(extra, (ready,) * 6)),
    )
    return (tuple(fields.items()), frames), expected


def exercise(engines, payload, expected=None):
    immutable(payload)
    before = repr(payload).encode()
    assert len(before) < 2 << 20
    setup, frames = payload
    assert type(setup) is type(frames) is tuple and 8 <= len(frames) <= 32
    assert len(dict(setup)) == len(setup)
    for doc, changes in frames:
        assert type(doc) is bytes and type(changes) is tuple
        assert len(dict(changes)) == len(changes)
    direct = example.direct(payload)
    assert len(direct) == len(frames)
    verify(direct, direct if expected is None else expected)
    results = tuple(example.integrated(engine, payload) for engine in engines)
    for result in results:
        verify(result, direct)
    assert repr(payload).encode() == before
    return direct, results


def main():
    tag = example.label()
    assert type(tag) is str and tag.isascii() and 1 <= len(tag) <= 70
    assert all(c.isalnum() or c in " -" for c in tag)
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True))
    saved = [exercise(engines, *hand_case())]
    previous = {}
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed) and jobs["local"] != jobs["turnover"]
        for mode, payload in jobs.items():
            assert previous.get(mode) != payload
            previous[mode] = payload
            saved.append(exercise(engines, payload))
            documents = [doc for doc, _ in payload[1]]
            size = sum(map(len, documents))
            assert 40 * 1024 <= size <= 300 * 1024
            print(seed, mode, len(documents), "snapshots", size, "bytes")
    for direct, results in saved:
        for result in results:
            verify(result, direct)
    print("PASS")


if __name__ == "__main__":
    main()
