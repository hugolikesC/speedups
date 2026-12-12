# When does the tape engine save time?

An independent run of the seven-program benchmark took **11.839 ms** for automatic execution and **231.157 ms** for native single stepping over the same 48,002,038 transitions. That is 19.53×. The short parity batch went the other way at 9.148 versus 8.943 ms. The [original measurements and commands](SUMMARY.md) show a similar pattern.

Run `python3 -B challenge.py` here, or pass `--binary build/tape-native` to reuse a build. The experiments below use five rounds in shuffled order, reporting median wall time on arm64 macOS with CPython 3.15.3. Building the executable took 1.559 s separately. Inputs are deterministic synthetic data. Setup, total and warm are separately timed, so the medians need not add up.

## A safe filter for every table

A run of at most `T` steps can read only cells from `1-T` through `T-1`. The last landing position may lie outside this interval. The program cannot write there after its budget expires.

`project` also bounds head movement along the control graph, allowing both read symbols at each state. For each direction it maximizes displacement across all paths up to the step limit or the number of states. Once a pass makes no improvement the bound holds for every longer path by induction. Otherwise the time bound remains safe. Edges into the stop state need no subsequent read.

The filter removes seed bits outside the resulting interval. It restores their ones count and the original extent after simulation. By induction all actual reads and writes agree. This preserves the semantic summary of successful runs. Work counters, cache hits and which runs fit a resource cap can change. The optimization targets summaries only.

| Four queries | Engine | Bits kept | Original ms | Setup ms | Total ms | Warm ms |
|---|---|---:|---:|---:|---:|---:|
| 257-step budget | Literal | 1,029 of 262,156 | 27.311 | 1.875 | 9.378 | 5.838 |
| Head confined to two cells | Auto | 8 of 262,156 | 26.567 | 1.628 | 7.691 | 6.186 |
| Search for 16 consecutive ones | Literal | All 262,144 | 34.778 | 0.377 | 33.820 | 34.431 |

Both engines run on each batch at width 16. The table uses the faster original engine in each case. Total includes projection, a fresh native process and restoration. Warm reuses the projected seeds, still launching a process. The first two totals improved by 2.91× and 3.45×. The final scan reads every bit. It removes nothing and adds preparation cost. A repeat measured 40.113 ms with the filter versus 32.850 ms without it for that literal scan. The same repeat still favored filtering in the two earlier cases at 9.592 versus 28.350 ms and 15.162 versus 31.202 ms. Another 170 summaries check signed offsets, zero budgets, halts and exact landing boundaries against unmodified literal runs.

## A faster path for one-way filters

For a table that always moves in one direction and never halts, `compile_window` checks whether every input word of some length `k ≤ 3` fixes the next state regardless of the starting state. If so, each write after the first `k` cells is a Boolean function of the last `k+1` bits. The compiler converts that truth table to XORs of ANDs. Shifts of a packed integer evaluate the function at all positions in parallel. The first cells are simulated directly. An ineligible table raises `ValueError`.

`transform(plan, x, n, start)` accepts a packed frame in read order, most significant bit first, with explicit length and zero-based starting state. It returns the final state and all packed writes. The benchmark counts the resulting ones for four noisy sensor frames of 65,539 bits each. The program emits the majority of the last three samples.

| Method | Setup µs | Total µs | Warm µs |
|---|---:|---:|---:|
| Python single stepping | 4.47 | 9,700.88 | 9,716.71 |
| Eight-bit lookup table | 450.54 | 1,288.46 | 886.79 |
| Compiled Boolean window | 366.83 | 407.62 | 68.11 |
| Hand-written majority formula | 317.50 | 354.54 | 42.51 |

The compiled method was 3.16× faster than a general byte lookup including setup, and 13.0× faster with the plan and packed frames ready. Neither caches answers. The specialized formula still won. On a single seven-bit frame, direct Python took 4.64 µs versus 14.72 µs for compilation and execution. Native totals printed by the script also include validation, transport, launch and richer output. They do not isolate execution speed.

The script checks 288 complete endpoints in both directions against three native runs each. It rejects a running-parity table, a reversing table and a halting table. Every timing fixture is checked against a separate majority calculation or an original literal run.
