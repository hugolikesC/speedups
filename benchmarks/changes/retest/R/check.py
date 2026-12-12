"""Replay synthetic journals directly and compare against two tick-by-tick models."""
from copy import deepcopy
from itertools import product
from random import getstate

from cases import cases


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def ticks(mask, count):
    return {j for j in range(count) if (mask >> j) % 2}


def room_model(card, state):
    key = "meeting/" + card
    if key not in state:
        return None
    day, start, length, party, features, entrance = state[key]
    needed = ticks(features, 8)
    window = set(range(start, start + length))
    possible = []
    for room in state[f"walk/{entrance}"]:
        capacity, equipment = state["room/" + room]
        occupied = ticks(state.get(f"busy/{day}/{room}", 0), 32)
        if party <= capacity and needed <= ticks(equipment, 8) and window.isdisjoint(occupied):
            possible.append(room)
    return possible[0] if possible else ""


def slot_model(ticket, state):
    key = "visit/" + ticket
    if key not in state:
        return None
    adviser, room, begin, end, duration = state[key]
    staff = state[f"staff/{adviser}"]
    space = state[f"space/{room}"]
    for start in range(begin, end - duration + 1):
        stop = start + duration
        if all((staff >> j) % 2 for j in range(start, stop)):
            if all((space >> j) % 2 for j in range(start, stop + 1)):
                return start
    return None


def check_queue(state, requested):
    tickets = {k[6:] for k in state if k.startswith("visit/")}
    require(tickets == set(requested) and len(tickets) == 48, "outstanding tickets")
    staff = [state[f"staff/{i}"] for i in range(6)]
    space = [state[f"space/{j}"] for j in range(4)]
    require(all(0 <= m < 2**48 for m in staff + space), "calendar length")
    require(all((m >> (20+i)) % 8 == 0 for i, m in enumerate(staff)), "lunch break")
    # Each live hold consumes 2 to 4 adviser ticks plus one extra room tick.
    work = 6 * 45 - sum(m.bit_count() for m in staff)
    occupied = 4 * 48 - sum(m.bit_count() for m in space)
    holds = occupied - work
    require(0 <= holds <= 24 and 2 * holds <= work <= 4 * holds, "hold accounting")


def same(got, expected):
    require(type(got) is type(expected) and got == expected, (got, expected))


def replay(case, model):
    name, evaluate, initial, frames = case
    frozen = deepcopy((initial, frames))
    require(type(initial) is dict and type(frames) is list, "input containers")
    require(all(type(k) is str and type(v) in (int, str, bytes)
                for k, v in initial.items()), "initial values")
    state = initial.copy()
    total = 0
    for index, frame in enumerate(frames):
        require(type(frame) is tuple and len(frame) == 2, "frame shape")
        delta, requests = frame
        require(type(delta) is dict and type(requests) is list, "frame containers")
        for k, v in delta.items():
            require(type(k) is str and (v is None or type(v) in (int, str, bytes)), "edit type")
            if v is None:
                state.pop(k, None)
            else:
                state[k] = v
        if model is slot_model:
            check_queue(state, requests)
        else:
            require(requests == [f"card-{i}" for i in range(36)], "meeting board")
            require(all(0 < v < 2**32 for k, v in state.items() if k.startswith("busy/")),
                    "room calendar")
        for request in requests:
            require(type(request) is str, "request type")
            reads = []

            def read(k):
                require(type(k) is str, "read key type")
                reads.append(k)
                return state.get(k)

            answer = evaluate(request, read)
            same(answer, model(request, state))
            same(evaluate(request, state.get), answer)
            total += 1
            if model is slot_model:
                adviser, room, begin, end, duration = state["visit/" + request]
                require(0 <= begin < end <= 48 and 2 <= duration <= min(end - begin, 4),
                        "visit window")
                require(reads == ["visit/" + request, f"staff/{adviser}", f"space/{room}"],
                        "ticket dependencies")
            elif request == "card-0" and index < 2:
                same(answer, "AB"[index])
                require("busy/0/A" in reads, "missed sparse calendar")
                require(("busy/0/B" in reads) == (index == 1), "unchanged room dependencies")
    require((initial, frames) == frozen, name + " changed during evaluation")
    return total


def edges(room, slot):
    state = {"meeting/x": bytes((0, 30, 2, 8, 3, 0)), "walk/0": "AB",
             "room/A": bytes((8, 1)), "room/B": bytes((8, 3))}
    same(room("x", state.get), "B")
    state["busy/0/B"] = 1 << 31
    same(room("x", state.get), "")
    del state["busy/0/B"]
    same(room("x", state.get), "B")
    same(room("missing", state.get), None)

    # Enumerate both free calendars on five ticks, including start zero.
    for begin, end, duration in ((0, 4, 2), (0, 4, 3), (1, 4, 2), (0, 3, 3)):
        visit = bytes((0, 0, begin, end, duration))
        for staff, space in product(range(32), repeat=2):
            state = {"visit/x": visit, "staff/0": staff, "space/0": space}
            same(slot("x", state.get), slot_model("x", state))
    full = (1 << 48) - 1
    state = {"staff/0": full, "space/0": full, "visit/x": bytes((0, 0, 46, 48, 2))}
    same(slot("x", state.get), None)
    state["visit/x"] = bytes((0, 0, 45, 47, 2))
    same(slot("x", state.get), 45)
    same(slot("missing", state.get), None)


def main():
    total = 0
    before = getstate()
    for seed in (13579, 24680, 88501):
        streams = list(cases(seed))
        require(streams == list(cases(seed)), "seed replay")
        require(all(type(c) is tuple and len(c) == 4 for c in streams), "case shape")
        require([c[0] for c in streams] == ["r-seminar-rooms", "r-adviser-slots"], "stream order")
        require([len(c[3]) for c in streams] == [36, 44], "frame count")
        total += replay(streams[0], room_model)
        total += replay(streams[1], slot_model)
    require(getstate() == before, "global random state")
    edges(streams[0][1], streams[1][1])
    require(total == 10224, "request total")
    print("OK. 10,224 journal answers, 4,096 calendar pairs and boundary checks.")


if __name__ == "__main__":
    main()
