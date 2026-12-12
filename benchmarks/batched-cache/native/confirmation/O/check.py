"""Dry-run the memory probe with a pure Python substitute and tracing disabled."""

import json

if __package__:
    from . import probe
else:
    import probe


def reference(evaluate, batches, max_entries):
    # Derive the final order from the last occurrences in the combined history.
    kept = {}

    def serve(keys):
        values = kept.copy()
        for key in keys:
            if key not in values:
                values[key] = evaluate(key)
        newest = list(dict.fromkeys(reversed(list(kept) + keys)))[:max_entries]
        kept.clear()
        kept.update((key, values[key]) for key in reversed(newest))
        return [values[key] for key in keys]

    yield from map(serve, batches)


class Disabled:
    """Exercise trace ownership and cleanup without taking any measurements."""
    active = False

    def is_tracing(self):
        return self.active

    def start(self, depth):
        assert not self.active and depth == 1
        self.active = True

    def get_traced_memory(self):
        assert self.active
        return 0, 0

    def reset_peak(self):
        assert self.active

    def stop(self):
        assert self.active
        self.active = False

    def collect(self):
        pass


def reject(fn, *args):
    try:
        fn(*args)
    except AssertionError:
        return
    raise AssertionError("invalid replay accepted")


def check():
    meter = Disabled()
    previous = probe.tracemalloc, probe.gc
    probe.tracemalloc = probe.gc = meter
    try:
        data = probe.measure(reference)
        assert not meter.active
        assert json.loads(json.dumps(data, allow_nan=False)) == data
        assert data["ok"] and len(data["cases"]) == 8
        for case in data["cases"]:
            k, name = case["K"], case["name"]
            assert case["P"] == {"hot": 8, "turnover": k + 16,
                                 "wide-repeat": k + 32, "wide-unique": k + 1024}[name]
            assert case["unique"] == {"hot": 8, "turnover": 400,
                                      "wide-repeat": 96, "wide-unique": 1088}[name]
            methods = case["methods"]
            assert methods["unlimited"]["calls"] == case["unique"]
            assert methods["lru_p"]["limit"] == case["P"]
            assert methods["lru_k"]["modeled_entries"] == methods["chain"]["modeled_entries"]
            if name == "wide-repeat" and k == 16:
                assert methods["lru_k"]["calls"] == 1408
                assert methods["chain"]["calls"] == 416

        rows = [["a", "b", "c", "a"]]
        expected = [[probe._label(key) for key in rows[0]]]
        reject(probe._audit, probe._lru, rows, 2, expected, ["a", "b", "c"])
        reject(probe._drop, reference, probe._none, 2, rows, expected)
        assert not meter.active
        meter.active = True
        try:
            probe.measure(reference)
        except RuntimeError:
            assert meter.active
        else:
            raise AssertionError("accepted a pre-existing trace")
        meter.active = False
        reject(probe._check, [bytearray(b"x")], [b"x"])
        repeated = [None]
        reject(probe._check_all, [repeated, repeated], [[None], [None]])
    finally:
        probe.tracemalloc, probe.gc = previous


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check()
    print("Synthetic output and protocol checks passed. No native code or tracing used.")
