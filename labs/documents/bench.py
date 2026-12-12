"""Compare direct processing, fixed blocks and content-defined reuse locally."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import platform
import statistics
import time
import unicodedata

if __package__:
    from .chunking import split_anchor, split_cdc, split_fixed
    from .reuse import Edit, MemoryCache, Policy, patch, process
    from .indexed import ScalarIndex
    from .splice import category_size, replace, update
    from .workloads import category_index, gallery, transform, workloads
else:
    from chunking import split_anchor, split_cdc, split_fixed
    from reuse import Edit, MemoryCache, Policy, patch, process
    from indexed import ScalarIndex
    from splice import category_size, replace, update
    from workloads import category_index, gallery, transform, workloads


@dataclass(frozen=True)
class Trial:
    total_ns: int
    first_ns: int
    calls: int
    processed: int
    occurrences: int

    @property
    def updates_ns(self):
        return self.total_ns-self.first_ns


def session(seed, count):
    """Record successive variable-length Unicode edits at known byte offsets."""
    docs, edits = [seed], [None]
    for i in range(count):
        data = docs[-1]
        a = (37799*i+1013) % len(data)
        while a < len(data) and data[a] & 0xC0 == 0x80:
            a += 1
        b = min(len(data), a+(i*11)%32)
        while b < len(data) and data[b] & 0xC0 == 0x80:
            b += 1
        inserted = f" [Δ{i} · 更新] ".encode()
        edits.append(Edit(a, b, inserted))
        docs.append(data[:a]+inserted+data[b:])
    return docs, edits


def trial(method, docs, reference, worker, namespace, edits=None):
    # No cache survives the history. Include its construction and the first
    # layout in cold time. Verify all output bytes outside the timed regions.
    total = calls = processed = occurrences = 0
    first = None
    prior = None
    def counted(block):
        nonlocal calls, processed
        calls += 1
        processed += len(block)
        return worker(block)
    for i, doc in enumerate(docs):
        begin = time.perf_counter_ns()
        if method == "whole":
            result = worker(doc)
        elif method in ("splice", "edit-splice"):
            if not i:
                current, result = doc, counted(doc)
            elif method == "edit-splice":
                current, result = replace(current, result, edits[i], counted, category_size)
            else:
                result = update(current, result, doc, counted, category_size)
                current = doc
        elif method in ("edit-index", "index"):
            if not i:
                index = ScalarIndex.build(doc, worker, width=2)
            elif method == "index":
                index = index.update(doc)
            else:
                index = index.replace(edits[i])
            result = index.join()
        else:
            if not i:
                cache = MemoryCache()
                mode = method.split("+")[0]
                if mode == "fixed2k":
                    policy = Policy("fixed", maximum=2048)
                elif mode == "edit-fixed":
                    policy = Policy("fixed")
                else:
                    policy = Policy("anchor" if method == "edit-log" else mode)
            if method.startswith("edit-") and i:
                rev = patch(prior, [edits[i]], worker, cache=cache, namespace=namespace)
            else:
                rev = process(doc, worker, policy=policy, namespace=namespace,
                              cache=cache, previous=prior)
            if method.endswith("+align") or method.startswith("edit-"):
                prior = rev
            result = rev.join()
        elapsed = time.perf_counter_ns()-begin
        if result != reference[i]:
            raise ArithmeticError(f"incorrect output in {method} version {i}")
        if i == 0:
            first = elapsed
        if method in ("splice", "edit-splice"):
            if current != doc:
                raise ArithmeticError("input splice mismatch")
            occurrences += 1
        elif method in ("edit-index", "index"):
            if index.source() != doc:
                raise ArithmeticError("index source mismatch")
            occurrences += index.pieces
            calls += index.calls
            processed += index.processed_bytes
        elif method == "whole":
            calls += 1
            occurrences += 1
            processed += len(doc)
        else:
            calls += rev.stats.calls
            occurrences += rev.stats.occurrences
            processed += rev.stats.processed_bytes
        total += elapsed
    return Trial(total, first, calls, processed, occurrences)


def compare(name, docs, methods, worker, namespace, rounds, edits=None):
    reference = [worker(doc) for doc in docs]
    volume = sum(map(len, docs))
    samples = {method: [] for method in methods}
    # Rotate the first timed method to reduce systematic ordering effects.
    for r in range(rounds):
        k = r % len(methods)
        for method in methods[k:]+methods[:k]:
            samples[method].append(trial(method, docs, reference, worker, namespace, edits))
    print(f"\n{name}   {len(docs)} versions   {volume:,} input bytes")
    print("method            blocks   mean_B  calls  fresh_bytes    saved   cold_ms    all_ms     vs_1x   edit_ms   edit_x")
    for method in methods:
        trials = samples[method]
        t = trials[0]
        if any((u.calls, u.processed, u.occurrences) !=
               (t.calls, t.processed, t.occurrences) for u in trials):
            raise ArithmeticError("nondeterministic work counts")
        cold = statistics.median(u.first_ns for u in trials)
        total = statistics.median(u.total_ns for u in trials)
        updates = statistics.median(u.updates_ns for u in trials)
        if method == "whole":
            base, base_updates = total, updates
        print(f"{method:17s} {t.occurrences:6d} {volume/t.occurrences:7.1f} {t.calls:6d} {t.processed:12d} "
              f"{1-t.processed/volume:7.2%} {cold/1e6:9.3f} {total/1e6:9.3f} "
              f"{base/total:8.2f}x {updates/1e6:9.3f} {base_updates/updates:7.2f}x")


def split_only(name, docs, rounds):
    modes = [
        ("fixed", lambda x: split_fixed(x, 4096)),
        ("fixed2k", lambda x: split_fixed(x, 2048)),
        ("cdc", lambda x: split_cdc(x, 1024, 2048, 4096)),
        ("anchor", lambda x: split_anchor(x, 1024, 2048, 4096)),
    ]
    volume = sum(map(len, docs))
    samples = {name: [] for name, _ in modes}
    counts = {}
    for i in range(rounds):
        k = i % len(modes)
        for kind, split in modes[k:]+modes[:k]:
            start = time.perf_counter_ns()
            chunks = [list(split(doc)) for doc in docs]
            elapsed = time.perf_counter_ns()-start
            samples[kind].append(elapsed)
            if any(b"".join(sections) != doc for sections, doc in zip(chunks, docs)):
                raise ArithmeticError("split reconstruction mismatch")
            unique = {b for sections in chunks for b in sections}
            work = (sum(map(len, chunks)), len(unique), sum(map(len, unique)))
            if counts.setdefault(kind, work) != work:
                raise ArithmeticError("nondeterministic split counts")
            del chunks
    print(f"\n{name}   {len(docs)} versions   {volume:,} input bytes")
    print("splitter     blocks  distinct  fresh_bytes    saved  median_ms     MB/s")
    for kind, _ in modes:
        total, distinct, fresh = counts[kind]
        ns = statistics.median(samples[kind])
        print(f"{kind:11s} {total:7d} {distinct:9d} {fresh:12d} "
              f"{1-fresh/volume:7.2%} {ns/1e6:10.3f} {volume*1000/ns:8.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", action="store_true", help="time splitters alone")
    parser.add_argument("--task", choices=["category", "html"], default="category")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--edits", type=int, default=24, help="updates in the edit-log session")
    parser.add_argument("--only", help="one workload name, or session")
    args = parser.parse_args()
    if args.rounds < 1 or args.scale < 1 or args.edits < 1:
        parser.error("rounds, scale and edits must be positive")
    data = workloads(args.scale)
    if args.only == "gallery":
        data = {"gallery": gallery(args.scale)}
    if args.only and args.only not in (*data, "session"):
        parser.error("choose one of " + ", ".join([*data, "gallery", "session"]))
    if args.split:
        print(platform.python_implementation(), platform.python_version(), platform.system(),
              platform.machine(), "splitting only, median rounds", args.rounds)
        for name, docs in data.items():
            if args.only is None or args.only == name:
                split_only(name, docs, args.rounds)
        if args.only == "session":
            split_only("session", session(data["unicode"][0], args.edits)[0], args.rounds)
        return
    if args.task == "category":
        worker = category_index
        ns = b"category-v1/"+unicodedata.unidata_version.encode()
    else:
        worker = transform
        ns = b"html-v1"
    print(platform.python_implementation(), platform.python_version(), platform.system(),
          platform.machine(), "task", args.task, "median rounds", args.rounds)
    print("Wall times include reassembly. edit_ms covers all versions after the first.")
    print("Ratios compare with direct whole-document execution in that column.")
    normal = ["whole", "fixed", "fixed2k", "cdc", "anchor", "paragraph",
              "fixed+align", "fixed2k+align", "anchor+align"]
    if args.task == "category":
        normal.extend(["splice", "index"])
    for name, docs in data.items():
        if args.only is None or args.only == name:
            compare(name, docs, normal, worker, ns, args.rounds)
    if args.only in (None, "session"):
        versions, edits = session(data["unicode"][0], args.edits)
        methods = ["whole", "fixed", "fixed2k", "anchor", "fixed+align", "fixed2k+align",
                   "anchor+align", "edit-fixed", "edit-log"]
        if args.task == "category":
            methods.extend(["splice", "index", "edit-splice", "edit-index"])
        compare("session", versions, methods, worker, ns, args.rounds, edits)


if __name__ == "__main__":
    main()
