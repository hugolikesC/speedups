"""Replay generated edits and check both shop views against direct lookups."""
if __package__:
    from .cases import cases
else:
    from cases import cases


def _path(state, slot):
    """Independent navigation lookup on a complete store snapshot."""
    try:
        pin = "pin/" + slot
        sku = state[pin] if pin in state else state["listing/" + slot]
        section = state["category/" + sku]
        parent = state["parent/" + section]
        pieces = [state["segment/" + node] for node in (parent, section)]
        pieces.append(state["handle/" + sku])
        return "/" + "/".join(pieces)
    except KeyError:
        return None


def _display(state, sku):
    fields = ("badge/" + sku, f"stock/{state['pickup']}/{sku}", "shipping/" + sku)
    return next((state[k] for k in fields if k in state), None)


def _read_view(evaluate, request, state):
    keys = []

    def read(key):
        assert type(key) is str
        keys.append(key)
        return state.get(key)

    result = evaluate(request, read)
    assert type(result) in (str, int, type(None))
    return result, keys


def _mapping(data, delete=False):
    assert type(data) is dict
    for key, value in data.items():
        assert type(key) is str
        assert type(value) in (str, int, bytes) or (delete and value is None)


def _stream(case, reference):
    name, evaluate, initial, frames = case
    _mapping(initial)
    assert type(frames) is list
    state = initial.copy()
    batches = []
    for delta, requests in iter(frames):
        _mapping(delta, delete=True)
        assert type(requests) is list
        for key, value in delta.items():
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        batches.append(set(requests))
        for request in requests:
            assert type(request) is str
            expected = reference(state, request)
            answer, trace = _read_view(evaluate, request, state)
            assert type(answer) is type(expected) and answer == expected, (name, request)
            again, repeated = _read_view(evaluate, request, state)
            assert type(again) is type(answer) and again == answer and repeated == trace
    return batches


def _edge_cases(link, badge):
    # The same path can point to a different product after a pin changes.
    state = {"listing/t": "a", "category/a": "c", "category/b": "c",
             "parent/c": "d", "segment/d": "decor", "segment/c": "lighting",
             "handle/a": "lamp", "handle/b": "lamp"}
    first, keys = _read_view(link, "t", state)
    assert first == "/decor/lighting/lamp" and "pin/t" in keys
    state["pin/t"] = "b"
    second, keys = _read_view(link, "t", state)
    assert first == second and "handle/b" in keys and "handle/a" not in keys
    del state["handle/b"]
    assert link("t", state.get) is None
    del state["pin/t"]
    assert link("t", state.get) == first
    del state["segment/d"]
    assert link("t", state.get) is None

    # A store switch can change the read set while leaving the count intact.
    state = {"pickup": "east", "stock/east/p": 4, "stock/west/p": 4,
             "shipping/p": "Tomorrow"}
    assert badge("p", state.get) == 4
    state["pickup"] = "west"
    value, keys = _read_view(badge, "p", state)
    assert value == 4 and "stock/west/p" in keys and "stock/east/p" not in keys
    state.update({"badge/p": "", "stock/west/p": 0})
    assert _read_view(badge, "p", state) == ("", ["badge/p"])
    del state["badge/p"]
    value = badge("p", state.get)
    assert type(value) is int and value == 0
    state["stock/west/p"] = "Counting stock"
    assert badge("p", state.get) == "Counting stock"
    del state["stock/west/p"]
    assert badge("p", state.get) == "Tomorrow"
    del state["shipping/p"]
    assert badge("p", state.get) is None


def main():
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    for seed in (0, 17419):
        nav, pickup = cases(seed)
        assert (nav[0], pickup[0]) == ("f-catalog-links", "f-pickup-badges")
        _edge_cases(nav[1], pickup[1])
        pages = _stream(nav, _path)
        panels = _stream(pickup, _display)
        assert len(pages) == 80 and all(len(batch) == 48 for batch in pages)
        assert all(batch == pages[0] for batch in pages[:40])
        assert len(set.union(*pages)) == 41 * 48
        assert len(panels) == 108 and [i for i, b in enumerate(panels) if not b] == [27, 54, 81]
        assert all(not batch or batch == panels[0] for batch in panels)
        assert sum(len(r) for _, r in nav[3]) == 4160
        assert sum(len(r) for _, r in pickup[3]) == 8820
        for case, replica in zip((nav, pickup), cases(seed), strict=True):
            assert case[0] == replica[0] and case[2:] == replica[2:]
    print("Both streams passed exact replay, locality, fallback and repeatability checks.")


if __name__ == "__main__":
    main()
