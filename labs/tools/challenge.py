"""Replay a fixed serial workflow with fresh outcomes. Run with python3 -B challenge.py."""
from importlib import import_module
from platform import python_version
from random import Random
from statistics import median
from time import perf_counter_ns

d = import_module(".dispatch", __package__) if __package__ else import_module("dispatch")


def compile_serial(jobs, registry, *, scope=d.Scope(), prioritize=False, symbolic=True):
    """Snapshot the plan once. Each call to the returned function runs a fresh batch."""
    state = d._Coordinator(jobs, registry, 1, scope, True, prioritize, False)
    dag, ready = state.dag, state.frontier
    representatives = list(range(len(dag.ids)))
    classes, steps = {}, []
    while not ready.done:
        i, = ready.take(1)
        ready.finish(i)  # Release depends on completion, including failures and skips.
        refs = tuple((name, state.position[r.source], r.path) for name, r in state.refs[i])
        encode = state.encoders[state.jobs[i].name]
        key, template = state.keys[i], state.args[i]
        group = None
        if symbolic and encode is not None:
            sources = tuple((name, representatives[p], path) for name, p, path in refs)
            shape = key
            if refs:
                # Each registered name has one encoder and policy in this plan.
                shape = encode(template) if template else state.jobs[i].name
            signature = dag.epochs[i], shape, sources
            representatives[i] = classes.setdefault(signature, i)
            if refs:
                group = representatives[i]
        steps.append((i, dag.ids[i], dag.exclusive[i], dag.explicit[i],
                      state.ops[i], template, refs, encode, key, group))

    def replay():
        out = [None] * len(steps)
        memo, resolved = {}, {}
        executed = reused = skipped = 0
        failed = aborted = False
        for i, uid, exclusive, parents, op, args, refs, encode, key, group in steps:
            if exclusive:
                memo.clear()
                aborted = failed
            skip = None
            if aborted:
                skip = "aborted"
            elif failed and any(not out[p].ok for p in parents):
                skip = "dependency_failed"
            prior = resolved.get(group) if group is not None else None
            if not skip and refs and prior is None:
                args = d._copy_tree(args)
                try:
                    for field, p, path in refs:
                        args[field] = d._extract(out[p].value, path)
                except (IndexError, KeyError):
                    skip = "invalid_binding"
                if not skip and encode is not None:
                    key = encode(args)
            if skip:
                skipped += 1
                result = d.Result(uid, None, skip)
            else:
                if prior is None and key is not None:
                    prior = memo.get(key)  # Equal values can come from different expressions.
                if prior is not None:
                    reused += 1
                    result = d.Result(uid, d._copy_tree(prior.value), prior.error)
                else:
                    executed += 1
                    result = d.Result(uid, *d._run(op, args if refs else d._copy_tree(args)))
                    if key is not None:
                        memo[key] = result
                if group is not None:
                    resolved[group] = result
            out[i] = result
            if not result.ok:
                failed = True
                if exclusive:
                    aborted = True
        return d.Batch(tuple(out), executed, reused, skipped)

    return replay


def check_failures():
    def extend(args):
        args["items"].append(9)
        return args["items"]

    ops = {"seed": d.Operation(lambda _: {"L": [7], "R": [7]}, pure=True),
           "bad": d.Operation(lambda _: 1 / 0, pure=True),
           "extend": d.Operation(extend, pure=True), "gate": d.Operation(lambda _: 0)}
    jobs = [d.Job("a", "seed", depends_on=("bad",)), d.Job("bad", "bad"),
            d.Job("b", "seed"), d.Job("c", "seed")]
    for uid, src, path in zip("defgh", "bcbbc", ("L", "L", "R", "missing", "missing")):
        jobs.append(d.Job(uid, "extend", bindings={"items": d.Ref(src, (path,))}))
    jobs.append(d.Job("gate", "gate"))
    want = d.dispatch(jobs, ops, workers=1)
    assert (want.executed, want.reused, want.skipped) == (3, 3, 4)
    assert [r.error for r in want.results] == [
        "dependency_failed", "operation_failed", *([None] * 5),
        "invalid_binding", "invalid_binding", "aborted"]
    for symbolic in (False, True):
        run = compile_serial(jobs, ops, symbolic=symbolic)
        got = run()
        assert got == want
        got.results[4].value.clear()
        assert got.results[5].value == [7, 9] and run() == want


def invoices(distinct, dense, width=64):
    """Two price changes, repeated product quotes and integer tax calculations."""
    revision, calls, jobs = [0], [], []

    def refresh(_):
        revision[0] += 1
        calls.append(("refresh", revision[0]))
        return revision[0]

    def quote(args):
        sku = args["line"].pop()
        calls.append(("quote", sku))
        return {"cents": [10000 + 11 * sku + revision[0]]}

    def tax(args):
        calls.append(("tax", args["net"]))
        return (11 * args["net"] + 5) // 10

    ops = {"refresh": d.Operation(refresh), "quote": d.Operation(quote, pure=True),
           "tax": d.Operation(tax, pure=True)}
    for phase in "AB":
        jobs.append(d.Job(phase, "refresh"))
        ids = tuple(f"{phase}q{i}" for i in range(width))
        jobs.extend(d.Job(uid, "quote", {"line": [i % distinct]}) for i, uid in enumerate(ids))
        for i, source in enumerate(ids):
            jobs.append(d.Job(f"{phase}t{i}", "tax", depends_on=ids if dense else (),
                              bindings={"net": d.Ref(source, ("cents", 0))}))

    def oracle(start):
        rows, trace = [], []
        for version, phase in enumerate("AB", start + 1):
            rows.append(d.Result(phase, version))
            prices = [10000 + version + 11 * (i % distinct) for i in range(width)]
            rows.extend(d.Result(f"{phase}q{i}", {"cents": [n]}) for i, n in enumerate(prices))
            rows.extend(d.Result(f"{phase}t{i}", n + (n + 5) // 10) for i, n in enumerate(prices))
            trace.append(("refresh", version))
            trace.extend(("quote", i) for i in range(distinct))
            trace.extend(("tax", n) for n in prices[:distinct])
        return d.Batch(tuple(rows), len(trace), len(rows) - len(trace), 0), trace

    return jobs, ops, revision, calls, oracle


def direct_invoices(jobs, ops):
    """Optimized for this two-phase layout, integer keys and successful operations."""
    refresh, quote, tax = (ops[k].function for k in ("refresh", "quote", "tax"))
    width = (len(jobs) - 2) // 4
    phases = []
    for start in (0, 2 * width + 1):
        lines = {j.id: j.arguments["line"][0] for j in jobs[start+1:start+1+width]}
        taxes = [(j.id, lines[j.bindings["net"].source])
                 for j in jobs[start+1+width:start+1+2*width]]
        phases.append((jobs[start].id, lines, taxes, tuple(dict.fromkeys(lines.values()))))

    def run():
        rows, calls = [], 0
        for uid, lines, taxes, skus in phases:
            rows.append(d.Result(uid, refresh({})))
            net = {s: quote({"line": [s]})["cents"][0] for s in skus}
            rows += [d.Result(q, {"cents": [net[s]]}) for q, s in lines.items()]
            due = {x: tax({"net": x}) for x in dict.fromkeys(net.values())}
            rows += [d.Result(t, due[net[s]]) for t, s in taxes]
            calls += 1 + len(net) + len(due)
        return d.Batch(tuple(rows), calls, len(rows) - calls, 0)

    return run


def measure(distinct, dense):
    jobs, ops, revision, calls, oracle = invoices(distinct, dense)

    def stock():
        return d.dispatch(jobs, ops, workers=1)

    def five(build):
        run = build()
        return [run() for _ in range(5)]

    actions = {"stock cold": stock, "stock x5": lambda: five(lambda: stock)}
    for label, build in (("direct", lambda: direct_invoices(jobs, ops)),
                         ("exact", lambda: compile_serial(jobs, ops, symbolic=False)),
                         ("symbolic", lambda: compile_serial(jobs, ops))):
        actions[label + " setup"] = build
        actions[label + " cold"] = lambda build=build: build()()
        actions[label + " warm"] = build()
        actions[label + " x5"] = lambda build=build: five(build)

    rng, order = Random(794), list(actions)
    samples = {label: [] for label in actions}
    for trial in range(5):
        rng.shuffle(order)
        series, traces = zip(*(oracle(10 * trial + 2 * i) for i in range(5)))
        want, trace = series[0], traces[0]
        for label in order:
            revision[0] = 10 * trial
            calls.clear()
            start = perf_counter_ns()
            result = actions[label]()
            elapsed = perf_counter_ns() - start
            if label.endswith("setup"):
                assert callable(result) and not calls
            elif label.endswith("x5"):
                assert result == list(series) and calls == sum(traces, [])
            else:
                assert result == want and calls == trace
                cents = [r.value["cents"] for r in result.results if type(r.value) is dict]
                assert len(set(map(id, cents))) == len(cents)
            samples[label].append(elapsed / 1e6)
            del result
    print(f"distinct={distinct}, dense={dense}, jobs={len(jobs)}, calls={len(trace)}")
    for label, values in samples.items():
        print(f"  {label:16s} {median(values):7.3f} ms")


def large_keys():
    """Repeated, cheap lookups with an expensive exact key."""
    rng, order = Random(42), [False, True]
    for size in (1, 16384):
        mask = 1 << (8 * size - 1)
        jobs = [d.Job(str(i), "sku", {"sku": i % 4, "mask": mask}) for i in range(32)]
        calls = []

        def lookup(a):
            calls.append(a["sku"])
            return a["sku"] if a["mask"] else -1

        ops = {"sku": d.Operation(lookup, pure=True)}
        samples = {False: [], True: []}
        rows = tuple(d.Result(str(i), i % 4) for i in range(32))
        for _ in range(5):
            rng.shuffle(order)
            for reuse in order:
                calls.clear()
                start = perf_counter_ns()
                b = d.dispatch(jobs, ops, workers=1, deduplicate=reuse)
                samples[reuse].append((perf_counter_ns() - start) / 1e6)
                n = 4 if reuse else 32
                assert b == d.Batch(rows, n, 32 - n, 0) and calls == list(range(4)) * (n // 4)
        print(f"mask bytes={size}, plain {median(samples[False]):.3f} ms, "
              f"reuse {median(samples[True]):.3f} ms")


if __name__ == "__main__":
    check_failures()
    print(f"Python {python_version()}, five shuffled rounds, median wall time")
    print("x5 includes setup and five consecutive batches. All other runs are single.")
    measure(8, True)
    measure(8, False)
    measure(64, False)
    large_keys()
