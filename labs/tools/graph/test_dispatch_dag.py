"""Compare scheduling with a separate serial interpreter on generated DAGs."""
import random
import unittest

if "." in (__package__ or ""):
    from ..dispatch import Job, Operation, PlanError, Ref, dispatch
else:
    from dispatch import Job, Operation, PlanError, Ref, dispatch


def field(source):
    return Ref(source, ("data", 0, "answer"))


def make_jobs(seed):
    """Build in causal order, then permute each pure region independently."""
    rng = random.Random(seed)
    jobs, previous = [], []
    for region in range(2 + seed % 2):
        root, twin, first = (f"{region}-{k}" for k in ("root", "twin", "first"))
        group = [
            Job(root, "read", {"base": 2}, cost=2),
            Job(twin, "read", {"base": 2}, cost=7),
            Job(first, "read", {"base": 3}, (twin,), {"x": field(root)}),
        ]
        for k in range(rng.randrange(2, 5)):
            ids = previous + [j.id for j in group]
            deps = tuple(rng.sample(ids, rng.randrange(3)))
            bindings = {key: field(rng.choice(ids)) for key in ("x", "y")}
            group.append(Job(f"{region}-{k}", rng.choice(("read", "fresh")),
                             {"base": rng.randrange(8)}, deps, bindings, rng.randrange(1, 15)))
        rng.shuffle(group)
        # Guarantee at least one forward binding in every region.
        if next(i for i, j in enumerate(group) if j.id == first) > next(
                i for i, j in enumerate(group) if j.id == root):
            group.reverse()
        jobs.extend(group)
        previous.extend(j.id for j in group)
        if region < 1 + seed % 2:
            jobs.append(Job(f"write-{region}", "write", {"base": region + 1},
                            bindings={"x": field(first)}))
            if seed % 3:
                jobs.append(Job(f"fence-{region}", "fence"))
    return jobs


def evaluate(store, name, args):
    if name == "write":
        store.append(store[-1] + args["x"] + args["base"])
    answer = store[-1] + args.get("base", 0) + 3*args.get("x", 0) - 2*args.get("y", 0)
    return {"data": [{"answer": answer}], "version": len(store)}


def serial(jobs, reuse):
    """Dense barrier edges, no planner and no memoized execution."""
    store = [11]
    results, signatures = {}, set()
    exclusive = {j.id for j in jobs if j.name in ("write", "fence")}
    prior = {j.id: set(j.depends_on) | {r.source for r in j.bindings.values()}
             for j in jobs}
    for i, j in enumerate(jobs):
        for earlier in jobs[:i]:
            if j.id in exclusive or earlier.id in exclusive:
                prior[j.id].add(earlier.id)
    epoch = hits = 0
    while len(results) < len(jobs):
        job = next(j for j in jobs if j.id not in results and prior[j.id] <= results.keys())
        args = dict(job.arguments)
        for key, ref in job.bindings.items():
            value = results[ref.source]
            for part in ref.path:
                value = value[part]
            args[key] = value
        if job.id in exclusive:
            epoch += 1
        elif reuse and job.name == "read":
            signature = (epoch, tuple(sorted(args.items())))
            hits += signature in signatures
            signatures.add(signature)
        results[job.id] = evaluate(store, job.name, args)
    return [(j.id, results[j.id]) for j in jobs], store, hits


class DispatchDAG(unittest.TestCase):
    def test_generated(self):
        for seed in range(72):
            jobs = make_jobs(seed)
            workers = (1, 2, 4)[seed % 3]
            reuse = bool(seed & 1)
            priority = bool(seed & 2)
            expected, writes, hits = serial(jobs, reuse)
            with self.subTest(seed=seed, workers=workers, reuse=reuse, prioritize=priority):
                store = [11]
                registry = {
                    "read": Operation(lambda a: evaluate(store, "read", a), pure=True,
                                      order_insensitive=True),
                    "fresh": Operation(lambda a: evaluate(store, "fresh", a), pure=True,
                                       reuse=False),
                    "write": Operation(lambda a: evaluate(store, "write", a)),
                    "fence": Operation(lambda a: evaluate(store, "fence", a),
                                       pure=True, exclusive=True),
                }
                batch = dispatch(jobs, registry, workers=workers, deduplicate=reuse,
                                 prioritize=priority)
                self.assertEqual([(r.id, r.value) for r in batch.results], expected)
                self.assertTrue(all(r.ok for r in batch.results))
                self.assertEqual(store, writes)
                self.assertEqual((batch.executed, batch.reused, batch.skipped),
                                 (len(jobs) - hits, hits, 0))
                # Reused outcomes must remain independent mutable trees.
                out = {r.id: r.value for r in batch.results}
                out["0-root"]["data"][0]["answer"] = None
                self.assertEqual(out["0-twin"]["data"][0]["answer"], 13)

    def test_forward_binding_across_barrier_prevents_all_execution(self):
        seen = []
        registry = {"read": Operation(seen.append, pure=True), "write": Operation(seen.append)}
        jobs = [Job("valid", "read"), Job("first", "read", bindings={"x": Ref("later")}),
                Job("change", "write"), Job("later", "read")]
        with self.assertRaises(PlanError):
            dispatch(jobs, registry, prioritize=True)
        self.assertEqual(seen, [])


if __name__ == "__main__":
    unittest.main()
