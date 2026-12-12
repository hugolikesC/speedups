"""Independent eager record checks and a fresh query traversal for every frame."""
import random
import re

from workload import cases


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def text(s):
    return re.sub(r"\s+", " ", (s or "").strip()) or None


def directory_truth(state):
    result, homes = [], []
    for start in range(0, 192, 4):
        street, unit, town, code = map(text, state[start:start + 4])
        problem = None
        if not re.fullmatch(r"[0-9]{5}", code or ""):
            problem = "bad postal code"
        if not town:
            problem = "missing town"
        if not street:
            problem = "missing street"
        label = None
        if not problem:
            line = street + (", " + unit if unit else "")
            label = f"{line}, {town} {code}"
        homes.append((problem, label))
        result.extend((street, unit, town, code, problem, label))

    for start in range(192, len(state), 4):
        home, raw_name, channel, raw_mail = state[start:start + 4]
        name = text(raw_name)
        pref = (text(channel) or "auto").lower()
        parts = (raw_mail or "").strip().split("@", 1)
        email = "@".join([parts[0]] + [p.lower() for p in parts[1:]]) or None
        issue = None
        if not email:
            issue = "missing email"
        elif not re.fullmatch(r"[^@\s]+@[^@\s]*\.[^@\s]*", email):
            issue = "bad email"
        route = ("post" if issue else "email") if pref == "auto" else pref
        problem = {"email": issue, "post": homes[home][0], "hold": "on hold"}.get(
            route, "unknown preference")
        if not name and route in ("post", "email"):
            problem = "missing name"
        preview = None
        if not problem:
            preview = f"{name} <{email}>" if route == "email" else name + "\n" + homes[home][1]
        result.extend((name, pref, email, issue, route, problem, preview))
    return tuple(result)


def parse_price(s):
    amount = (s or "").strip()
    if not amount:
        return None
    if not re.fullmatch(r"[0-9]{1,6}\.[0-9]{2}", amount):
        return -1
    return 100 * int(amount[:-3]) + int(amount[-2:])


def listing_truth(state):
    result = []
    for start in range(0, len(state), 8):
        code, title, mode, price, offer, stock, weight, file = state[start:start + 8]
        code, mode = text((code or "").upper()), text((mode or "").upper())
        title, file = text(title), text(file)
        price, offer = parse_price(price), parse_price(offer)
        identity = None if title else "missing title"
        if not re.fullmatch(r"P-[0-9]{6}", code or ""):
            identity = "bad stock code"
        pricing, effective = None, price
        if (price or 0) <= 0:
            pricing, effective = "bad price", None
        elif offer is not None:
            if offer < 1 or offer >= price:
                pricing, effective = "bad offer", None
            else:
                effective = offer
        supply = None
        if mode == "DOWNLOAD":
            if not file:
                supply = "missing file"
        elif mode in ("PICKUP", "PARCEL"):
            if stock is None or stock < 0:
                supply = "bad stock"
            elif mode == "PARCEL" and stock > 0 and (weight is None or weight < 1):
                supply = "missing weight"
        else:
            supply = "unknown delivery"
        first = next((v for v in (identity, pricing, supply) if v is not None), None)
        status = "digital" if mode == "DOWNLOAD" else str(stock)
        card = None if first else " | ".join((code, title, str(effective) + "c", status))
        result.extend((code, title, mode, price, offer, file, identity, pricing,
                       effective, supply, first, card))
    return tuple(result)


def scalar(v):
    return (v is None or type(v) is int and abs(v) <= 10**18
            or type(v) is str and len(v) <= 2048)


def inspect_frame(state, count, compute, requests, truth):
    """Trace the requested closure. Then check unrequested questions separately."""
    memo, traces, depth = {}, {}, {}

    def evaluate(q):
        if q in memo:
            return memo[q]
        inputs, edges = set(), []
        height = 1

        def read(i):
            require(type(i) is int and 0 <= i < len(state), ("read", i))
            inputs.add(i)
            edges.append(("read", i))
            return state[i]

        def ask(p):
            nonlocal height
            require(type(p) is int and 0 <= p < q, ("ask", q, p))
            edges.append(("ask", p))
            answer = evaluate(p)
            inputs.update(i for i, _ in traces[p][0])
            height = max(height, depth[p] + 1)
            return answer

        value = compute(q, read, ask)
        require(height <= 24 and scalar(value), ("question", q, height, value))
        require(type(value) is type(truth[q]) and value == truth[q], (q, value, truth[q]))
        depth[q] = height
        memo[q] = value
        traces[q] = (tuple((i, state[i]) for i in sorted(inputs)), tuple(edges), value)
        return value

    answers = tuple(map(evaluate, requests))
    require(answers == tuple(truth[q] for q in requests), "request order")
    demanded = traces.copy()
    for q in range(count):
        evaluate(q)
    return demanded, max(depth.values())


def audit(sample, oracle):
    initial, count, compute, frames = sample
    require(type(initial) is tuple and 60 <= len(initial) <= 800 and all(map(scalar, initial)), "inputs")
    require(type(count) is int and 150 <= count <= 2000 and callable(compute), "questions")
    require(type(frames) is list and 60 <= len(frames) <= 160, "frames")
    state, last = list(initial), {}
    total = reached = recurring = stable = switches = height = 0
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "frame")
        edits, requests = frame
        require(type(edits) is dict and type(requests) is tuple and len(requests) <= 200, "batch")
        for i, v in edits.items():
            require(type(i) is int and 0 <= i < len(state) and scalar(v), ("edit", i, v))
            state[i] = v
        require(all(type(q) is int and 0 <= q < count for q in requests), "requests")
        truth = oracle(state)
        require(len(truth) == count, "oracle size")
        observed, depth = inspect_frame(state, count, compute, requests, truth)
        height = max(height, depth)
        total += len(requests)
        reached += len(observed)
        for q, trace in observed.items():
            if q in last:
                recurring += 1
                switches += trace[1] != last[q][1]
                if trace[0] == last[q][0]:
                    stable += 1
                    require(trace == last[q], ("inconsistent replay", q))
            last[q] = trace
    require(2000 <= total <= 20000 and 12000 <= reached <= 120000, "volume")
    require(switches > 0, "no observed branch changes")
    print(f"{total} requests, {reached} reached, {stable}/{recurring} unchanged inputs, "
          f"{switches} changed traces, depth {height}")


def main():
    before = random.getstate()
    oracles = {"member-delivery-checks": directory_truth, "listing-import-checks": listing_truth}
    for seed in (1, 2):
        data = cases(seed)
        require(type(data) is dict and data.keys() == oracles.keys(), "case names")
        require(data == cases(seed), "generation changed")
        for name, sample in data.items():
            print(seed, name, end="  ")
            audit(sample, oracles[name])
        require(data == cases(seed), "workload mutated")
    require(before == random.getstate(), "global random state changed")
    print("All checks passed")


if __name__ == "__main__":
    main()
