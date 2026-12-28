# First use of an installed native wheel

**Primary comparison.** In a fresh CPython process, does the bundled native operation return the complete first answer sooner than the existing application loop? Compare medians for each interpreter, task, input mix and size. Include all losses. Compare the portable operation with both methods on exactly the same inputs. The one-time cost of a local build is a separate question.

## Installation and clocks

Use regular non-debug GIL CPython 3.13 and 3.15 on the same Apple Silicon Mac. Install the corresponding pinned `macosx_11_0_arm64` wheel once in a new, offline virtual environment. Check installed Python, C and extension bytes against the archive and precompile the package with ordinary timestamp-based bytecode. This study charges no arm for downloading, installing or precompiling a wheel. It does not time first boot or a cold disk. Shared operating system caches, standard library bytecode and shared libraries may already be warm.

The four arms use a new interpreter for each observation. Disable site initialization and bytecode writes and insert only the explicit environment's package directory ahead of the standard library. Apply the same flags, worker and interpreter to the direct controls. Fix the worker hash seed at 762931. Prepare all test files outside the clocks. The worker reads and decodes fresh inputs. No application callback, training sample, saved plan or compiled extension can carry state from a previous observation.

1. **Launch to reply** starts in the parent immediately before launching Python and stops on receipt of one ready byte. This includes interpreter startup, application imports, input reading, all library work and the signal. The child retains its full result and waits for an acknowledgment before checking the result and producing diagnostic output. Exclude final serialization, transfer of diagnostics, result disposal and process exit.
2. **Import to reply** starts inside the worker immediately before the library import or the direct computation, after the common application imports and input preparation. It stops when the complete reply is available in memory. Include all package imports, any engine binding, dynamic loading and dispatch. The same run supplies both clocks. These two measurements are correlated.
3. Preserve the input read, explicit import, build if any, engine binding if any and execution intervals. A lazy import or load inside a call is charged there. An explicit import interval alone cannot quantify total loading costs. Use `perf_counter_ns` throughout.

## Applications

| Arm | Product labels | Shipping rates |
| --- | --- | --- |
| D | `tuple(map(clean, items))` | A direct Python loop with the same pricing formula and fresh per-frame rates |
| C | Repeat D in another interpreter | Repeat D in another interpreter |
| P | `speedups.first.map_once(clean, items)` | `Accelerator().first_integers(score, post, payload)` |
| N | `speedups.first.map_bundled(clean, items)` | `Accelerator.from_bundled().first_integers(score, post, payload)` |

D is the designated control. C estimates process and call noise and must never replace D based on which was faster. D and C import no Speedups modules. All label arms perform Unicode NFKC normalization, case folding and whitespace cleanup. Each shipping job has eight equal frames. Use eight editable zone rates, apply absolute changes before each frame, add the parcel charge and then round the total including the surcharge. Return one answer per input position in order.

Use 16, 256, 1,024, 4,096, 16,384 and 65,536 total positions in each application. Add 262,144 for shipping. For every size test a repeated vocabulary of `max(2, min(128, n//16))` values and a separate all-unique input. In the repeated shipping jobs change one zone on alternating frames. In the unique jobs change all zones after the initial frame. The shipping comparison changes both repetition and edit rates together. It cannot isolate either factor alone. Use synthetic seeds 73 and 211. Preserve distinct equal-valued inputs when decoding files. All outputs, including every earlier frame, must remain available at the stop reading.

Use one four-row Williams square per case and seed. Each method occurs once in each position and each directed pair of distinct methods occurs once in adjacent positions per square. Order the labels, rows and cases deterministically using SHA-256 as specified in `protocol.py`. Interleave cases across rows. This gives eight paired blocks per cell and 832 new processes per interpreter. Do not trim outliers, select a preferred order or count any preliminary run on a held input as a warm-up.

## Build or load

After the main panel, run four separate pairs at 16,384 repeated shipping positions, two per seed with both orders. Each arm uses another fresh interpreter. Compare N with L, which imports the local builder, calls `fastprogram.build` on the installed C source in a new directory, binds `Accelerator.from_native(program_path=...)` to that artifact and serves the same first report. Include all build work in L and report its duration separately. This measures the first use of two ways to acquire native code after installation. Reusing a previous local build or spreading its cost over later work is outside this comparison. No arm in the main panel pays L's compilation cost.

## Checks and reporting

Register the revision, complete package sources, two wheel hashes, extension hashes, scripts, inputs, answers and orders before measuring. Use a quiet host with no concurrent measurements. Check each answer's exact types, length, ordering, value and input identity after the ready signal. Abort a recording on a failed child or discrepancy. Verification reconstructs all schedules, arithmetic and answer identities from the registered files. It cannot authenticate physical times. Execution replay requires a matching trusted wheel.

Use the unrounded median of eight times in each main cell, storing doubled nanoseconds to preserve half units. Report D/N, P/N and D/P. Above one favors the denominator. Show individual paired wins, ties and losses for N against D, and the median absolute D–C gap. Report the earliest tested size where N beats D by median. Also report the first size where N beats **both** direct medians at that size and all larger tested sizes. List any later reversals against D. A single observation near the upper end, or a difference comparable with the D–C gap, is weak evidence. No interpolation, statistical independence or general speed guarantee follows.
