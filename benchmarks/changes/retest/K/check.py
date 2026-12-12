"""Direct replay against independent window oracles, with optional timings."""
from statistics import median
import sys
from time import perf_counter_ns

from cases import cases


def _peak_at(request, state):
    site, number = request.split("@")
    end = int(number)
    values = [state.get(f"main/{site}/{i}", state.get(f"backup/{site}/{i}"))
              for i in range(end - 12, end)]
    totals = [sum(triple) for triple in zip(values, values[1:], values[2:])
              if None not in triple]
    if not totals:
        return None
    q, r = divmod(max(totals), 3)
    return q + (r == 2)


def _age_at(lane, state):
    end = state["closed"] + 1
    times = [60 * minute + event for minute in range(end - 15, end)
             for event in state.get(f"events/{lane}/{minute}", b"") if not event & 64]
    return 60 * end - max(times) if times else None


def _apply(state, delta):
    for k, v in delta.items():
        if v is None:
            state.pop(k, None)
        else:
            state[k] = v


def _direct(fn, initial, frames):
    state = initial.copy()
    read = state.get
    output = []
    for delta, requests in frames:
        _apply(state, delta)
        output.append([fn(request, read) for request in requests])
    return output


def _check(stream, oracle):
    name, fn, initial, frames = stream
    assert type(initial) is dict and type(frames) is list
    assert all(type(k) is str and type(v) in (int, bytes, str) for k, v in initial.items())
    state = initial.copy()
    previous = {}
    changed = removed = False
    count = 0

    def read(k):
        assert type(k) is str
        visits.add(k)
        return state.get(k)

    for pair in frames:
        assert type(pair) is tuple and len(pair) == 2
        delta, requests = pair
        assert type(delta) is dict and type(requests) is list
        assert all(type(k) is str and (v is None or type(v) in (int, bytes, str))
                   for k, v in delta.items())
        removed |= any(v is None and k in state for k, v in delta.items())
        _apply(state, delta)
        if oracle is _age_at:
            for k, packet in state.items():
                if k != "closed":
                    assert 0 <= state["closed"] - int(k.split("/")[-1]) < 15
                    assert type(packet) is bytes and all(e < 128 and (e & 63) < 60 for e in packet)
                    seconds = [e & 63 for e in packet]
                    assert seconds == sorted(seconds)
        for request in requests:
            assert type(request) is str
            visits = set()
            answer = fn(request, read)
            expected = oracle(request, state)
            assert type(answer) is type(expected) and answer == expected
            changed |= request in previous and previous[request] != visits
            previous[request] = visits
            count += 1
    assert changed and removed
    return count


def _edges(peak, age):
    power = {"main/x/0": 0, "backup/x/0": 99, "main/x/1": 2,
             "main/x/2": 0, "main/x/4": 900}
    assert peak("x@12", power.get) == 1
    del power["main/x/1"]
    assert peak("x@12", power.get) is None
    power["backup/x/1"] = 1
    assert peak("x@12", power.get) == 0
    del power["main/x/0"]
    assert peak("x@12", power.get) == 33

    scans = {"closed": 30, "events/x/15": bytes([59]), "events/x/16": bytes([0]),
             "events/x/30": bytes([65, 123])}
    assert age("x", scans.get) == 900
    del scans["events/x/16"]
    assert age("x", scans.get) is None
    scans["events/x/30"] = bytes([1, 59, 123])
    assert age("x", scans.get) == 1


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for the checks")
    for seed in (197, 30719, 829102):
        streams = list(cases(seed))
        assert [row[0] for row in streams] == ["k-meter-peak", "k-scan-age"]
        _edges(streams[0][1], streams[1][1])
        for stream, oracle in zip(streams, (_peak_at, _age_at)):
            name, fn, initial, frames = stream
            count = _check(stream, oracle)
            message = f"{seed} {name}  {len(frames)} frames  {count} answers checked"
            if "--time" in sys.argv:
                times = []
                for _ in range(11):
                    start = perf_counter_ns()
                    result = _direct(fn, initial, iter(frames))
                    times.append(perf_counter_ns() - start)
                    del result
                message += f"  direct median {median(times[2:]) / 1e6:.3f} ms"
            print(message)
        assert streams == list(cases(seed))


if __name__ == "__main__":
    main()
