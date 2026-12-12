"""Offline adversarial and seeded property tests for a record prefix builder.

Run this module directly, or import run() for a compact report. The oracle
encodes whole payloads with the standard library, independently of the
builder's item encoding, chunk layout and batch ordering algorithm.
"""

from dataclasses import dataclass
from itertools import permutations
import json
import random

if __package__:
    from .prefixes import RecordPrefix, common_prefix, common_bytes, plan, measure, restore
else:
    from prefixes import RecordPrefix, common_prefix, common_bytes, plan, measure, restore


SEED = 0x50524658
TRIALS = 96
TEXTS = (
    "",
    " ",
    "\t\n\r\n  ",
    "\0quoted\"string\\with/slashes",
    "\u00e9",
    "e\u0301",
    "\u2066mixed\u2069 \u202e text\u202c",
    "日本語، العربية हिन्दी",
    "👩🏽‍💻 🇦🇺",
    "\ufeff\ufeff\u00a0\u200b\u2028\u2029",
    '"}], "records": [{"value":"separate"}]',
    '{"a":1,"a":2}',
    "{{field}}\n---\nsize: 0",
    "</item>\r\n<item>",
)


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def wire(value):
    """Preserve object order, numeric spellings and all Unicode code points."""
    return json.dumps(
        value, allow_nan=False, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")


@dataclass(frozen=True)
class Expected:
    scope: str
    header: bytes
    items: tuple[bytes, ...]
    body: bytes


def expected(records, *, scope="", fields=None, array_key="records"):
    obj = {} if fields is None else dict(fields)
    obj[array_key] = []
    # Removing the final ]} leaves the opening array in the header.
    header = wire(obj)[:-2]
    obj[array_key] = records
    return Expected(scope, header, tuple(map(wire, records)), wire(obj))


def reference_common(left, right):
    if (left.scope, left.header) != (right.scope, right.header):
        return 0
    for index, (a, b) in enumerate(zip(left.items, right.items)):
        if a != b:
            return index
    return min(len(left.items), len(right.items))


def reference_bytes(left, right):
    """Scan the entire plain document, including delimiters and partial UTF-8."""
    if (left.scope, left.header) != (right.scope, right.header):
        return 0
    for index, (a, b) in enumerate(zip(left.body, right.body)):
        if a != b:
            return index
    return min(len(left.body), len(right.body))


def build_and_render(builder, suffix, ref, tag):
    """Check the direct renderer independently of the prepared snapshot."""
    req = builder.build(suffix)
    rendered = builder.render(suffix)
    require(type(rendered) is bytes and rendered == ref.body, (tag, "render"))
    return req


def check_prepared(req, ref, tag):
    require(req.scope == ref.scope, (tag, "scope"))
    chunks = req.chunks()
    require(type(chunks) is tuple and all(type(c) is bytes for c in chunks),
            (tag, "chunk types"))
    require(b"".join(chunks) == ref.body, (tag, "chunk boundaries"))
    require(type(req.items) is tuple and all(type(b) is bytes for b in req.items),
            (tag, "item types"))
    require(req.items == ref.items, (tag, "individual item bytes"))
    require(type(req.item_count) is int and req.item_count == len(ref.items),
            (tag, "item count"))
    body = req.body()
    require(type(body) is bytes and body == ref.body, (tag, "whole payload bytes"))
    a, b = req.payload(), req.payload()
    require(type(a) is dict and type(b) is dict and a is not b, (tag, "fresh payload"))
    require(wire(a) == ref.body == wire(b), (tag, "payload order and values"))
    require(common_prefix(req, req) == len(ref.items), (tag, "self match"))
    require(common_bytes(req, req) == len(req) == len(ref.body), (tag, "self bytes"))


def prepare(records, split=0, *, scope="", fields=None, array_key="records"):
    settings = dict(scope=scope, fields=fields, array_key=array_key)
    ref = expected(records, **settings)
    prefix, suffix = records[:split], records[split:]
    before = wire([prefix, suffix, settings])
    template = RecordPrefix(prefix, **settings)
    req = build_and_render(template, suffix, ref, (array_key, split))
    fixed = ref.header + b",".join(ref.items[:split])
    require(template.prefix_bytes == len(fixed), "static byte count")
    require(req.chunks() == (fixed, ref.body[len(fixed):]), "static/dynamic split")
    require(wire([prefix, suffix, settings]) == before, "builder mutated arguments")
    check_prepared(req, ref, (array_key, split))
    return req, ref


def check_pair(first, second, tag):
    req, a = first
    other, b = second
    count = reference_common(a, b)
    length = reference_bytes(a, b)
    for left, right in ((req, other), (other, req)):
        value = common_prefix(left, right)
        require(type(value) is int and value == count, (tag, "common", value, count))
        actual = common_bytes(left, right)
        require(type(actual) is int and actual == length, (tag, "bytes", actual, length))
    return count


def check_totals(cases, order=None):
    entries = [entry for entry, _ in cases]
    totals = measure(entries) if order is None else measure(entries, iter(order))
    refs = [ref for _, ref in cases]
    if order is not None:
        refs = [refs[i] for i in order]
    expected_counts = (
        len(refs), sum(len(r.body) for r in refs), sum(len(r.items) for r in refs),
        sum(reference_bytes(a, b) for a, b in zip(refs, refs[1:])),
        sum(reference_common(a, b) for a, b in zip(refs, refs[1:])),
    )
    got = (totals.documents, totals.total_bytes, totals.total_items,
           totals.shared_bytes, totals.shared_items)
    require(got == expected_counts, ("overlap totals", got, expected_counts))
    return totals


def _objective(cases, path, oracle):
    return sum(oracle(cases[i][1], cases[j][1]) for i, j in zip(path, path[1:]))


def check_plan(cases, tag, improve=False, window=None, mode="bytes"):
    entries = [req for req, _ in cases]
    original = tuple(map(id, entries))
    order = plan(entries, mode=mode, window=window)
    if mode == "bytes" and window is None:
        require(plan(entries) == order, (tag, "default plan"))
    require(type(order) is list and all(type(i) is int for i in order)
            and sorted(order) == list(range(len(cases))), (tag, "permutation", order))
    require(tuple(map(id, entries)) == original, (tag, "input order changed"))
    require(restore([("result", i) for i in order], iter(order))
            == [("result", i) for i in range(len(order))], (tag, "restore"))
    for index, (req, ref) in enumerate(cases):
        require(req.body() == ref.body, (tag, "entry changed", index))

    size = window or max(1, len(entries))
    keys = [(ref.scope, ref.header) for _, ref in cases]
    previous = {}
    for i in order:
        key = keys[i], cases[i][1].body
        require(i > previous.get(key, -1), (tag, "duplicate stability", i))
        previous[key] = i
    for start in range(0, len(entries), size):
        ids = order[start:start+size]
        raw = keys[start:start+size]
        require(sorted(ids) == list(range(start, start+len(raw))), (tag, "window", start))
        grouped = [key for key in dict.fromkeys(raw) for _ in range(raw.count(key))]
        require([keys[i] for i in ids] == grouped, (tag, "partition order", start))
        # Full bytes give an independent optimum for each window. The links
        # crossing windows are measured separately in check_compiled_layouts.
        ranks = {key: rank for rank, key in enumerate(dict.fromkeys(raw))}
        baseline = sorted(ids, key=lambda i: (ranks[keys[i]], cases[i][1].body))
        oracles = (reference_common, reference_bytes) if mode == "bytes" else (reference_common,)
        for oracle in oracles:
            require(_objective(cases, ids, oracle) == _objective(cases, baseline, oracle),
                    (tag, "window objective", start))

    for i, j in zip(order, order[1:]):
        check_pair(cases[i], cases[j], (tag, i, j))
    before = check_totals(cases)
    result = check_totals(cases, order)
    if improve:
        require(result.shared_items > before.shared_items, (tag, "no item clustering"))
        require(result.shared_bytes > before.shared_bytes, (tag, "no byte clustering"))
    if 2 <= len(cases) <= 7 and window is None:
        # Exhaust every ordering on tiny fixtures, independent of the planner.
        for oracle, score in ((reference_common, result.shared_items),
                              (reference_bytes, result.shared_bytes)):
            if mode == "items" and oracle is reference_bytes:
                continue
            scores = [[oracle(a, b) for _, b in cases] for _, a in cases]
            best = max(sum(scores[i][j] for i, j in zip(p, p[1:]))
                       for p in permutations(range(len(cases))))
            require(score == best, (tag, "suboptimal tiny plan", score, best))
    return result.shared_items


def check_byte_positions():
    # The split may occur inside the encoding of a single Unicode character.
    # A control character can instead diverge partway through a JSON escape.
    pairs = [("é", "ê", 1), ("🙂", "🙃", 3), ("\n", "\t", 1),
             ("\0", "\x01", 5), ('"', "\\", 1), ("a", "b", 0)]
    offsets = (0, 1, 15, 16, 17, 31, 32, 33, 95, 96, 97, 223, 224, 225,
               4095, 4096, 32767, 32768, 32769, 65537)
    for split in (0, 1):
        static = [{"first": True}][:split]
        builder = RecordPrefix(static)
        for index, offset in enumerate(offsets):
            a, b, extra = pairs[index % len(pairs)]
            lead = "x"*offset
            left, right = [{"s": lead+a}], [{"s": lead+b}]
            first_ref, second_ref = expected(static+left), expected(static+right)
            first = (build_and_render(builder, left, first_ref, "left bytes"), first_ref)
            second = (build_and_render(builder, right, second_ref, "right bytes"), second_ref)
            count = check_pair(first, second, ("partial bytes", split, offset))
            require(count == split, ("partial item", count, split))
            stem = wire({"records": static+[{"s": lead}]})[:-4]
            require(common_bytes(first[0], second[0]) == len(stem)+extra,
                    ("partial encoding", split, offset))
    return len(offsets)*2


def check_aliases():
    # Shared acyclic values must be accepted even if they occur in one record.
    leaf = [{"flag": True, "limit": 1}]
    fields = {"attrs": leaf}
    prefix = [{"left": leaf, "right": leaf}]
    snapshot = expected(prefix, fields=fields)
    lazy = RecordPrefix(prefix, fields=fields)
    leaf[0]["flag"] = False
    prefix.append({"later": 1})
    fields.clear()
    check_prepared(build_and_render(lazy, [], snapshot, "mutated fields"),
                   snapshot, "mutated before first build")

    for key in ("records", "行"):
        shared = {"pieces": ["initial", {"value": 7}]}
        static = [{"content": shared}]
        dynamic = [{"data": shared}]
        fields = {"meta": {"nested": shared}, "scale": -0.0}
        settings = dict(scope="local", fields=fields, array_key=key)
        ref = expected(static + dynamic, **settings)
        # Freeze the expected static part independently before any mutation.
        old_static, old_settings = json.loads(wire([static, settings]))
        builder = RecordPrefix(static, **settings)
        first = build_and_render(builder, dynamic, ref, "before mutation")
        # Mutate every input before the first call to any result method.
        shared["pieces"][1]["value"] = 8
        static.clear()
        fields["scale"] = 1
        fields["added"] = False
        dynamic[0]["data"] = {"different": []}
        dynamic.append({"added": True})
        check_prepared(first, ref, (key, "post-build mutation"))
        second_ref = expected(old_static + dynamic, **old_settings)
        second = build_and_render(builder, dynamic, second_ref, "after mutation")
        dynamic[0]["data"]["different"].append(3)
        check_prepared(second, second_ref, (key, "template snapshot"))
        check_pair((first, ref), (second, second_ref), "after argument mutation")

        payload = first.payload()
        payload[key][0]["content"]["pieces"].append(False)
        payload[key][1]["data"]["pieces"][0] = "changed"
        payload["meta"]["nested"]["pieces"][1]["value"] = 19
        payload.clear()
        check_prepared(first, ref, (key, "mutated returned payload"))
        for attr in ("scope", "items", "item_count"):
            try:
                setattr(first, attr, getattr(first, attr))
            except (AttributeError, TypeError):
                continue
            raise AssertionError(("assignable Prepared field", attr))


def check_boundaries():
    head = {"kind": "row", "content": "fixed"}
    second = {"type": "result", "output": [{"x": 1, "y": 2}]}
    tail = {"text": "x"*4096 + "a"}
    full = [head, second, tail]
    cases = [prepare(full, split) for split in range(4)]
    cases.extend([
        prepare([head]), prepare([head, second], 2),
        prepare([head, {"type": "result", "output": [{"y": 2, "x": 1}]}]),
        prepare([head, {"output": [{"x": 1, "y": 2}], "type": "result"}]),
        prepare([head, second, {"text": "x"*4096 + "b"}], 1),
        prepare(full, scope="group "), prepare(full, scope="group"),
        prepare(full, array_key="records "), prepare(full, array_key="rows"),
        prepare(full, fields={}), prepare(full, fields={"records": []}, array_key="rows"),
        prepare(full, fields={"meta": {"type": "item", "name": "f"}}),
        prepare(full, fields={"meta": {"name": "f", "type": "item"}}),
        prepare(full, fields={"z": 1, "a": 2}),
        prepare(full, fields={"a": 2, "z": 1}),
        prepare(full, scope="é"), prepare(full, scope="e\u0301"),
        prepare(full, array_key="é"), prepare(full, array_key="e\u0301"),
        prepare(full, fields={"scope": "group", "fields": [], "array_key": "rows"}),
        prepare(full, scope="x", array_key="x", fields={"X": {"x": None}}),
    ])
    for atom in (False, 0, 0.0, -0.0, True, 1, 1.0, "é", "e\u0301"):
        cases.append(prepare([head, {"v": atom}]))
        cases.append(prepare(full, fields={"v": atom}))
    for i, first in enumerate(cases):
        for j, second_case in enumerate(cases[:i]):
            check_pair(first, second_case, ("boundary", i, j))
    check_plan([], "empty")
    check_plan(cases[:1], "one")
    check_plan(cases + cases[::3], "mixed, repeated references")
    # A useful plan can cluster these paths without changing the entries.
    alternating = [prepare([head, {"path": i % 2}, {"leaf": i}], 1)
                   for i in range(12)]
    score = check_plan(alternating, "interleaved", improve=True)
    tiny = [alternating[0], alternating[1], alternating[2], alternating[0],
            cases[4], cases[0]]
    for mode in ("bytes", "items"):
        check_plan(tiny, "small exhaustive ordering", mode=mode)
        for width in (1, 2, 5, len(cases)+1):
            check_plan(cases, "windowed", mode=mode, window=width)
    return len(cases), score


def check_repeated_scopes():
    # Python equality conflates True, 1 and 1.0. The wire representation must
    # distinguish these even when nested, after switching away and back.
    scopes = ("", "a", "a\0", "a\0b", "é", "e\u0301")
    seen = {}
    group = []
    for value in (True, 1, 1.0, True):
        for scope in scopes:
            key = (scope, wire(value))
            row = {"nested": [{"value": value}]}
            case = prepare([{"fixed": 1}, row], 1, scope=scope,
                           fields={"attrs": [{"value": value}]})
            for (previous_scope, previous_wire), previous in seen.items():
                expected_count = 2 if (previous_scope, previous_wire) == key else 0
                require(check_pair(previous, case, "repeated scopes") == expected_count,
                        ("scope or field collision", key))
            seen[key] = case
            group.append(case)
    check_plan(group, "repeated scopes")
    return len(group)


def check_compiled_layouts():
    """Exercise shared layouts and two limits of suffix-only reasoning."""
    def case(layout, fixed, suffix, **settings):
        ref = expected(fixed + suffix, **settings)
        row = build_and_render(layout, suffix, ref, "compiled layout")
        check_prepared(row, ref, "compiled layout")
        return row, ref

    # A large fixed array with empty, single, repeated and extended suffixes.
    # A closing bracket sorts after a comma in wire order. Both attachments
    # still need byte and complete-record comparisons at their exact boundary.
    fixed = [{"id": i, "enabled": i % 2 == 0} for i in range(256)]
    settings = dict(scope="archive", array_key="entries", fields={"version": 4})
    layout = RecordPrefix(fixed, **settings)
    a, b, c = {"id": 1}, {"text": "é"}, {"text": "ê"}
    suffixes = [[a, b], [], [a, c], [a], [a, b, c], [a, b], [{"id": 10}]]
    same = [case(layout, fixed, suffix, **settings) for suffix in suffixes]
    for mode in ("bytes", "items"):
        check_plan(same, "shared fixed array", mode=mode)
    for i, left in enumerate(same):
        for right in same[:i]:
            check_pair(left, right, "shared array boundary")

    # Two compiled arrays can have the same scope and header. Sorting only
    # their variable parts would interleave A, B, A and miss a shared record.
    heads = {name: [{"fixed": name}] for name in ("A", "B")}
    layouts = {name: RecordPrefix(head) for name, head in heads.items()}
    mixed = [case(layouts[name], heads[name], [{"v": i}]) for i, name in enumerate("ABA")]
    naive = sorted(range(len(mixed)), key=lambda i: mixed[i][1].items[1:])
    naive_score = check_totals(mixed, naive)
    good_score = check_totals(mixed, plan([row for row, _ in mixed]))
    require(naive_score.shared_bytes < good_score.shared_bytes and
            naive_score.shared_items < good_score.shared_items, "mixed layout counterexample")
    for mode in ("bytes", "items"):
        check_plan(mixed, "different arrays, same header", mode=mode)

    # Both orders have the same optimal score inside each two-row window.
    # Across the boundary only the original order has an identical pair.
    head = [{"fixed": "head"}]
    layout = RecordPrefix(head)
    windows = [case(layout, head, [{"v": letter}]) for letter in "ABBA"]
    check_plan(windows, "window boundary", window=2)
    original = [0, 1, 2, 3]
    independent = [0, 1, 3, 2]
    for oracle in (reference_common, reference_bytes):
        for start in (0, 2):
            require(_objective(windows, original[start:start+2], oracle) ==
                    _objective(windows, independent[start:start+2], oracle),
                    "equal within-window scores")
    original_score = check_totals(windows, original)
    independent_score = check_totals(windows, independent)
    require(original_score.shared_bytes > independent_score.shared_bytes and
            original_score.shared_items > independent_score.shared_items,
            "cross-window score difference")
    return {
        "fixed_records": len(fixed),
        "suffix_variants": len(same),
        "mixed_tail_only_bytes": naive_score.shared_bytes,
        "mixed_optimum_bytes": good_score.shared_bytes,
        "original_boundary_total": original_score.shared_bytes,
        "independent_boundary_total": independent_score.shared_bytes,
    }


class OtherList(list):
    pass


class OtherDict(dict):
    pass


class OtherString(str):
    pass


class OtherInt(int):
    pass


def check_invalid():
    count = 0

    def reject(label, call):
        nonlocal count
        try:
            call()
        except (ValueError, TypeError):
            count += 1
            return
        raise AssertionError(("invalid value accepted", label))

    good = [{"ok": 1}]
    for name in ("scope", "array_key"):
        for value in (None, True, 1, b"key", "\ud800", OtherString("name")):
            reject((name, repr(value)), lambda: RecordPrefix(good, **{name: value}).build([]))
    reject("empty array key", lambda: RecordPrefix(good, array_key="").build([]))
    for key in ("records", "rows", "é", "e\u0301", "x\0y"):
        reject(("override", key),
               lambda: RecordPrefix(good, fields={key: None}, array_key=key).build([]))
    for fields in ([], OtherDict(x=1), (), True, 1, {"bad": object()}):
        reject(("shape", repr(fields)), lambda: RecordPrefix(good, fields=fields).build([]))
    reject("empty batch", lambda: RecordPrefix([]).build([]))
    reject("empty render", lambda: RecordPrefix([]).render([]))
    template = RecordPrefix(good)
    for bad in (None, "text", {}, (), ({"x": 1},), [True], [0], ["string"], [[]],
                [{}], [None], OtherList([{"x": 1}]), [OtherDict(x=1)]):
        reject(("prefix", type(bad).__name__), lambda: RecordPrefix(bad).build([]))
        reject(("suffix", type(bad).__name__), lambda: template.build(bad))
        reject(("render", type(bad).__name__), lambda: template.render(bad))
    for suffix in ([{}, {"a": 1}], [{"a": 1}, {}], [{"a": 1}, OtherDict(x=1)]):
        reject("invalid object in multi-record render", lambda: template.render(suffix))
    cycle = []
    cycle.append(cycle)
    values = [
        float("nan"), float("inf"), -float("inf"), b"bytes", bytearray(b"data"),
        ("tuple",), {1, 2}, object(), complex(1, 1), OtherInt(1), OtherString("str"),
        OtherDict(x=1), OtherList([]), {1: "wrong"}, {None: "wrong"},
        {OtherString("name"): 1}, {"\udfff": 1}, "\ud800", "\udfff", "\ud83d\ude00",
        cycle,
    ]
    for pos, value in enumerate(values):
        nested = {"root": [{"deep": value}]}
        reject((pos, "prefix"), lambda: RecordPrefix([nested]).build([]))
        reject((pos, "suffix"), lambda: template.build([nested]))
        reject((pos, "single render"), lambda: template.render([nested]))
        reject((pos, "multiple render"), lambda: template.render(good + [nested]))
        reject((pos, "fields"), lambda: RecordPrefix(good, fields=nested).build([]))
    docs = [build_and_render(template, suffix, expected(good + suffix), "valid after errors")
            for suffix in ([], [{"next": 1}])]
    for value in (0, -1, 1.0, False, True, "2", OtherInt(2)):
        reject(("window", repr(value)), lambda: plan(docs, window=value))
    for mode in ("", "BYTES", "invalid", None):
        reject(("mode", mode), lambda: plan(docs, mode=mode))
    for order in ([], [0], [0, 0], [1, 1], [-1, 0], [0, 2], [0, 1, 2], [0, True],
                  [False, 1], [0, 1.0], [0, OtherInt(1)]):
        reject(("measure", order), lambda: measure(docs, iter(order)))
        reject(("restore", order), lambda: restore(docs, iter(order)))
    # Invalid suffixes must not poison a later valid build on the same object.
    ref = expected(good)
    check_prepared(build_and_render(template, [], ref, "after rejection"), ref, "after rejection")
    return count


def text_value(rng):
    return "".join(rng.choice(TEXTS) for _ in range(rng.randrange(1, 4)))


def json_value(rng, depth):
    branch = rng.randrange(6 if depth else 4)
    if branch == 0:
        return rng.choice((None, False, True))
    if branch == 1:
        return rng.choice((-1, 0, 1, 2**53-1, -2**53+1))
    if branch == 2:
        return rng.choice((-0.0, 0.0, 1.0, 1e-120, 1.25))
    if branch == 3:
        return text_value(rng)
    if branch == 4:
        return [json_value(rng, depth-1) for _ in range(rng.randrange(4))]
    keys = rng.sample(("a", "b", "é", "e\u0301", "records", "\0", "10", "2"), rng.randrange(4))
    return {key: json_value(rng, depth-1) for key in keys}


def check_random():
    rng = random.Random(SEED)
    group = []
    for i in range(TRIALS):
        settings = {
            "scope": text_value(rng),
            "array_key": "key-" + text_value(rng),
            "fields": rng.choice((None, {}, {"b": json_value(rng, 3), "a": text_value(rng)})),
        }
        n = rng.randrange(1, 8)
        records = [{"value": json_value(rng, 3), "text": text_value(rng)} for _ in range(n)]
        first = prepare(records, rng.randrange(n+1), **settings)
        other = prepare(records, rng.randrange(n+1), **settings)
        require(check_pair(first, other, (i, "repartition")) == n, i)
        where = rng.randrange(n)
        variant = list(records)
        variant[where] = {**records[where], "new": i}
        mutated = prepare(variant, rng.randrange(n+1), **settings)
        require(check_pair(first, mutated, (i, "changed item")) == where, i)
        different = prepare(records, 0, **{**settings, "scope": settings["scope"] + "\0"})
        require(check_pair(first, different, (i, "different scope")) == 0, i)
        group.extend((first, other, mutated, different))
        if len(group) >= 32 or i+1 == TRIALS:
            rng.shuffle(group)
            check_plan(group, ("mixed random", i))
            group.clear()


def run():
    check_aliases()
    partial = check_byte_positions()
    boundaries, score = check_boundaries()
    repeated = check_repeated_scopes()
    layouts = check_compiled_layouts()
    rejected = check_invalid()
    check_random()
    return {
        "boundary_cases": boundaries,
        "clustered_item_score": score,
        "compiled_layouts": layouts,
        "invalid_inputs": rejected,
        "partial_byte_pairs": partial,
        "random_trials": TRIALS,
        "repeated_scope_cases": repeated,
        "seed": SEED,
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
