# Can a short suffix settle a long history?

Fix this algorithm, comparison and application interface before opening the transfer submissions. The application authors know the type of optimization under study. They supply independent domains and a specialist for each. These are synthetic tests of a small finite-state calculation. They cannot show that one implementation speeds up arbitrary programs.

## Submission

Each of the 99 assigned folders A through CU supplies a trusted standalone workload.py using the standard library. The runner accepts a separate root containing those folders. No author module is needed to develop or test the algorithms.

* cases(seed) returns an exact dict containing one fixed printable ASCII label of 1–80 characters mapped to a pair (table, histories). Use deterministic local randomness. Keep the label and table fixed and vary the histories across seeds.
* table is a tuple of A bytes objects, one for each event code. Each has length S and contains successor states below S. Both A and S range from 1 to 256. Code zero has no privileged meaning.
* histories is a tuple of pairs (initial, events). The initial integer is in 0 through S−1. The events are bytes with values below A. Use 8–128 independent histories per generated batch. Lengths are 0–65,536 with 32,768–262,144 events in total.
* All types are exact built-ins. Boolean values cannot substitute for integers. The jobs require only final states. Start each history at its initial state and replace s by table[e][s] for each event e in chronological order. Empty streams preserve the initial state. Return a tuple of plain integers in the original order.
* special(label, table, histories) must compute that result for any valid histories under the domain table. The executable API allows an empty batch, all valid starting states, all valid event combinations and any sizes down to zero within the upper limits. Domain logic is welcome. The specialist may not depend on seed, generated lengths, record order or generator artifacts. No cached answers, persisted indexes, hidden summaries, input mutation, retained state across calls or lookahead.

## Lock and checks

The two local seeds are 1 and 2. The two recorded seeds are **802201** and **624917**. Hash all common sources and every available workload.py with --freeze before executing candidates. This step also records missing files or declared rejections. The optional --failures file maps assigned codes to public, printable, single-line reasons. It is accepted only at freeze.

The --check stage creates the eligibility register before clocks run. Check the generated shape, determinism, table identity and distinct histories on all four seeds. Check complete specialist answers against a separate fold, including empty batches, all starting states and event codes, reordered duplicate histories and additional valid event combinations. Exercise the shared Python and C kernels and counted paths. A candidate contract failure is registered with its phase. A kernel mismatch stops the test. Preserve all 99 slots, input hashes and rejection reasons. Do not replace excluded programs or tune the method after opening. Stop and investigate any inconsistency after checking. Keep preflight failures visible.

## Methods

| Method | Included algorithm |
| --- | --- |
| Direct | C row-pointer setup and the full chronological lookup loop. |
| Reset | C detects every constant transition row and searches back to the last such event. A single reset code allows word-at-a-time negative tests. Forward evaluation resolves the rest. |
| Converge | C tries a bounded certificate for the suffix. Endpoint agreement requires a monotonicity proof or a full state map. On failure use the reset-aware loop. |
| Python | A complete chronological lookup loop in Python. |
| Bytes | Python reverse composition by bytes.translate, checking every possible incoming state. Inspect at most 128 events or a sixteenth of the length, then resolve the remaining prefix with a reset-aware loop. Pause for six eligible histories after two missed searches. |
| Hand | The author's domain-specific Python method on the same raw data. |

## Measurement

Use one host and regular GIL CPython 3.13 and 3.15 with PYTHONHASHSEED=280173. Compile the C extension from the same source with the interpreter's configured C compiler, -O3 and C11. Exclude imports, compilation, generating records, preparing fresh immutable inputs, explicit collection before each pass, instrumentation and correctness checks. Each call gets fresh byte objects, preserving aliases of a shared bytes object within a batch. Charge all algorithm-specific setup, scanning, detection, fallback, result allocation and release of temporary working state. Keep every answer alive until after timing and compare it again at the end of the series.

Use two cost boundaries on identical inputs. Provided assumes previously validated immutable inputs. The shared validator creates a fresh opaque ticket before timing and releases it afterwards. Checked creates and releases that ticket inside every timed call, even for Hand and the Python methods. It validates all tuple shapes, lengths, starting states, transitions and event codes. A bound of 256 makes every byte legal. The ticket retains only the unmodified inputs. It carries no decoded row pointers, reset metadata, summaries or answers. Table construction by application generators is outside both boundaries. Neither boundary measures file ingestion.

For each code and seed, vary the order of the two boundaries by a hash of the stream name. Give every method one excluded warm pass in the listed order. Score six shuffled rotations of offsets 0, 1, 5, 2, 4, 3. Each method occurs once per position and every directed pair of different neighbors occurs once. Use perf_counter_ns for each complete batch. Retain all six raw observations. Report the mean of the middle two as the median. Unexpected errors or unequal complete results abort recording.

## Interpretation

The primary algorithmic comparison uses **Native**, the faster median of Direct and Reset on each stream. **Best** takes the fastest of the five alternatives, including Hand. These are oracle baselines. Report each individual comparison as well. Divide each baseline by Converge. Show every stream and both cost boundaries, sums of medians, geometric means with equal stream weight, strict wins, ties, losses and extremes. Give a separate split for the presence of constant rows, determined by the table alone. Instrument native work outside timing. A certificate can remove many forward transitions while buying little wall time after validation. Short streams, already cheap resets and noncoalescing trajectories can favor a simpler loop. Results against Python mix an algorithm change with a language change.
