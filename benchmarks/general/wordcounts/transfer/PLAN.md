# Selecting an identifier-ranking method before transfer

This comparison asks whether any of 33 general methods can preserve a practical advantage when token extraction and change discovery are paid for on complete versions of unfamiliar files. The unit is one ordered stream. Workload authors and entry authors have separate assignments. This design prescribes one development choice and one transfer panel.

## Contract

A factory receives an immutable tuple of distinct nonempty bytes matching
~~~text
[A-Za-z_][A-Za-z_0-9]*
~~~
and an integer k from 1 through vocabulary size. Its returned callable receives one complete bytes snapshot at a time, including possible empty input. Count exact case-sensitive matches of maximal ASCII letter, digit or underscore runs. Runs beginning with digits contribute nothing. Return a plain tuple of k plain integer IDs, descending by occurrence count and then ascending by original vocabulary position, starting from zero. Include zero-count IDs. Every old answer remains valid. All inputs have exact built-in types. No future input, coordinates, application hints or state passed between streams.

The independent oracle uses a regular expression to find maximal runs, maps matches to integer IDs and stably sorts a dense count vector. It compares every retained tuple and element after each pass, including warmups. The untimed probe also checks simultaneous instances, extreme k, empty files, arbitrary separators, long runs, shifted boundaries, reversions and old answers. This is differential evidence over finite inputs.

## Enrollment and selection

1. Freeze the driver, plan, common source dependencies, original fixture and SHA-256 of each of 99 modules before timing. Only opaque file hashes may be read for applications AH through CU before choice. Retain missing slots and any excluded sources with public reasons. No replacement or patching after freeze. All code must be trusted local Python.
2. Check entries A through AG and the fixed methods. Disqualify any entry that fails import, the probe or a development answer. Register each error. Direct, Split and Package must pass. A failure by Known is recorded and excludes that comparator. At least one entry must qualify.
3. Use CPython 3.13 only for selection. Development has the public 58-snapshot file history, with the sorted unique identifiers of its first version supplied in advance and k of 8. The five other streams come from Random(601117) in samples.py. They cover sparse local splices, a changing log window, repeated dashboard snapshots, full replacements with many ranks and short forms with many zero ties. Give every stream equal weight.
4. Each method gets one unscored warm pass per stream. For development, score four further passes using two orders independently keyed by stream and their reverses. This balances mean position. Use the median **total** time on each stream. Rank eligible entries by the smallest product of twice those six medians using integer arithmetic. This maximizes the geometric mean of speed ratios against any common positive per-stream comparator. Ties follow assignment order A through Z, then AA through AG. Control methods never enter selection.
5. Publish the development record, eligibility and choice before importing any transfer module. The offline gate recomputes the exact choice and checks hashes. The publication sequence requires an external timestamped record. No adjustment using transfer results, interpreter 3.15, first-answer times or test failures.

## Transfer

Use the one fixed winner, Known from incremental.py and three fixed controls. Direct uses Counter and sorting, Split uses byte translation, splitting, Counter and sorting. Both reuse the last answer on byte-identical consecutive versions. Package extracts all counts before applying deltas to the existing TopK implementation. Known is a separate general incremental method. Their source identities are fixed in records.py.

Applications AH through CU each supply ordinary and adverse profiles at seeds 117709637 and 930846151. This yields up to 264 streams per interpreter. Validate exact types, a lowercase hyphenated label, repeat generation, distinct inputs across the four cases, 16–768 vocabulary tokens of at most 160 bytes, 20–44 snapshots, at most 100,000 bytes each and 60,000–650,000 bytes total. Record adjacent rank changes even for constant or always-changing results. Neither speed nor the number of rank changes is an admission rule. Reject an invalid generator as a whole with a recorded reason. The register retains every unavailable slot.

Preflight all available transfer methods on all accepted streams. A reply error by Known or the winner removes only that affected pairing and remains visible. Any missing or incorrect winner answer precludes a claim of complete correctness. There is no reselection. The three mandatory controls must agree. A new error or data mismatch after preflight stops the run. Disclose any such interruption and preserve prior completed parts. Use one or six fixed sequential processes per interpreter. Part i covers codes 11(i−1)+1 through 11i in transfer assignment order. Merge exactly six disjoint parts if split. No overlapping benchmark runs.

For n available methods use the rotations of offsets 0, 1, −1, 2, −2, … truncated to n and then each reversal, on a permutation keyed by stream. Each method appears twice per position. Each distinct directed neighbor pair occurs twice. With all five methods this gives ten scored calls after one warm pass. Check the same streams against the recorded fingerprints on both CPython 3.13 and 3.15. Multiple seeds, profiles and generated applications can be related. No independence assumption.

## Clock and reporting

Precompute answers and input fingerprints outside timing. Use the same machine and hash seed 280173. Run with bytecode writes and site initialization disabled. Each pass gets fresh equal bytes via memoryview copies before the clock to limit inherited hash caching. Each full pass constructs a new factory instance, makes the first call, records the first timestamp, obtains every remaining reply in order and drops its last local callable reference. The final timestamp follows that release. Retain the complete list of replies through both timestamps. Use perf_counter_ns differences from immediately before setup. Do not subtract baseline costs. Force a full collection before each stream and a young-generation collection before each scored pass, outside timing. Leave automatic GC on. Deferred collection may outlive a pass.

This measures an in-process service with already supplied vocabulary and documents. Module loading, preparation of the vocabulary, file I/O, copies, oracle, checks, report generation and process startup are excluded. Python and library caches may remain warm. All input-dependent setup, matching, change detection, counting, ranking, result construction and synchronous release are included. No tokenization index is supplied.

Report summed medians and separately the setup-through-first medians. Compute exact strict wins, ties and losses before rounding. Show paired geometric means, ranges, and full transfer medians for every stream. The fastest comparator per stream uses hindsight and includes Known where available. Missing pairs always reduce the stated denominator. The goal is to expose where a selected method survives a change in application, including every loss. These measurements alone provide no general speed or novelty guarantee.
