# How far can observed reads justify reuse?

For a deterministic black box, a completed evaluation certifies an exact answer wherever all its reads still give the same answers. **With no other knowledge of the evaluator, the union of those certificates is also the exact limit of safe reuse.** A decision trie reaches this limit in evaluator calls. It can still lose badly in work or memory.

Run `python3 -B check.py` in this directory with Python 3.10+ and its standard library. All examples are invented. The test reports counts, without timing any implementation.

## Model

`candidate.py` exports `run(evaluate, initial, frames)`. Each frame supplies a complete dictionary of replacements or deletions and a list of request IDs. The method applies the entire patch first and yields a fresh answer list in request order before reading another frame. A deletion or an absent key gives `None`. Keys and request IDs are exact strings. Stored values are exact strings, bytes or integers, excluding booleans. An answer can additionally be an exact boolean or `None`. Its type matters.

An evaluation is total, deterministic and side-effect free. It can only observe the request ID and answers from `read(key)` on that snapshot. Repeated reads are allowed. The algorithm may evaluate only a currently requested ID with correct reads. There is no callable inspection, identity dependence, clock, retained callback, future frame or unreported source of facts.

## Exact limit

Fix a request. A transcript lists the keys read in order, their answers, and the final result. A snapshot is **covered** if it gives the recorded answers to every read in at least one observed transcript for that request. Ignore duplicate occurrences of a key when checking this condition.

1. **Sufficiency.** Before the first read the computation has the same request. After any identical prefix it must make the same next decision. On a covered snapshot every next read returns the recorded value, so induction forces the same termination and exact answer. Distinct attainable read transcripts for one request cover disjoint sets of snapshots. Otherwise that common snapshot would have two different deterministic executions.
2. **Necessity for a universal guarantee.** Take any finite, feasible history. Make one finite decision tree per observed request. Each common prefix forces the same next key or the same terminal answer. Keep every observed edge, including repeated reads. Return a fixed default whenever a request or next answer is unseen. This defines a total deterministic evaluator on all inputs. Make a second evaluator changing only the default, for example from `-1` to `-2`. Both reproduce every historical read and output. An uncovered snapshot must leave the observed tree before any terminal. The two evaluators disagree there. Any algorithm skipping that call would see identical evidence in both worlds and be wrong in at least one.
3. **Consequence.** With just one last transcript and no other information, all its answers must match to justify skipping. With more history, any matching transcript suffices. Earlier observations of other request IDs do not help in general, since the trees can be chosen separately. The first occurrence of every distinct request and read transcript forces an evaluation. Later occurrences can all be skipped. The trie therefore attains the minimum number of evaluator invocations for every stream under this contract, with unrestricted storage.

A changed read can be irrelevant to the actual function. The necessity result limits what an opaque caller can certify. Known semantics, extra promises about outputs or an interface that can resume a computation can change the problem. Even when the order of past reads was discarded, the ambiguity proof still applies by choosing a feasible ordering consistent with the observations.

## How the trie works

Every decision node stores one key, with edges indexed by typed values including absence. Terminals hold the exact result, including `False`, `0` or `None`. Within a fixed snapshot, repeated reads yield an answer already determined by the first occurrence. Removing those repetitions leaves the next new key determined by the compressed prefix. A lookup follows just one path through all stored histories.

An unseen edge requires a full real evaluation. The method records first occurrences in insertion order and adds the missing suffix. Learning a prefix helps find saved answers. It does not let an opaque caller resume execution halfway through the callback. Results for duplicate IDs are shared within a frame. All history belongs to one run.

On a hit with `d` distinct read keys, the first lookup for that ID in the frame probes `d` current values. A scan through `h` stored transcripts might check up to `h*d` values if each has at most `d` keys. On a miss the trie pays for the failed prefix, the entire evaluation and insertion. It stores the logical state, the distinct learned prefixes and answers, and temporary frame data. Dictionary costs depend on hashing, equality and value sizes.

There is a matching probe bound **only when a validator has no information about the current snapshot beyond individual key lookups**. If it skips an unprobed read key on a covered path, change that key to a fresh value absent from the finite history. Its first occurrence is still reached and now leads to an unseen branch. All validator observations stay fixed. The ambiguity proof rules out that shortcut. The supplied edit journal changes this argument. It can prove stability without looking up the keys again.

`hybrid.py` illustrates that distinction separately from the standalone candidate. It uses the local trie and keeps reverse dependencies for just the currently active answer per ID. A changed key removes active answers but preserves all dormant branches. Every probe on a failed lookup belongs to the actual evaluation prefix, so watching the lookup and any reevaluation gives precisely the distinct current reads. Hot unchanged answers need no traversal. Maintaining the reverse index costs extra work.

## Exact counterexamples

Each requested invoice reads its plan, that plan's rate, its units and a cap. It returns the smaller of the charge and the cap. Each row has 128 invoice requests.

| Stream | Direct | Invalidate on change | Last record | Two records, LRU | Trie or hybrid |
| --- | ---: | ---: | ---: | ---: | ---: |
| Alternate two plans | 128 | 128 | 128 | 2 | 2 |
| Cycle through three plans | 128 | 128 | 128 | 128 | 3 |
| Change units then restore before demand | 128 | 128 | 1 | 1 | 1 |
| New unit count, same capped total | 128 | 128 | 128 | 128 | 128 |

These are evaluator invocations. Multiply by four for reads inside evaluations. Two versions suffice for the alternating workload. A cycle one longer than the capacity defeats least-recently-used retention. The restoration example has 127 additional frames with no requests. In the last row all answers equal 100, yet the 128 different unit counts force 128 evaluations. Direct execution takes 512 state reads. Including failed probes the trie uses 893 explicit `state.get` calls and the hybrid uses 1,021 including edit comparisons. With 128 unchanged requests on separate frames the trie uses 512 and the hybrid four. These counts omit other dictionary operations, allocation and bookkeeping.

The trie can grow without bound. A request reading `b` independent bits can visit `2**b` distinct paths. Even a single key with `m` observed values can encode an arbitrary table of `m` output bits. After seeing all entries, return to a common snapshot. To avoid every later reevaluation, a policy without access to old outputs or inputs must distinguish all `2**m` tables. Otherwise two tables leave identical retained state and a later request at a differing entry defeats the policy. This requires at least `m` bits of retained information in the worst case.

The additional exhaustive test traverses 1,024 snapshots forward and backward, including absences, repeated keys, empty IDs, duplicate requests and type changes. It checks 10,245 direct evaluations against 49 distinct learned traces. Two explicit alternative evaluators replay an identical partial history. Across 5,120 request and snapshot pairs they agree on all 3,488 covered pairs and disagree on all 1,632 uncovered pairs.
