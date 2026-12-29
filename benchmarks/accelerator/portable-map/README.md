# A portable map on changing inputs

The [plan](PLAN.md) asks whether a first call can benefit from repetition that starts late. Compare the development leader with **Map** on 72 other applications. Look at **Reverse**, where repetition starts halfway through, and **Unique**, where avoiding work cannot help. A total can hide losses on short calls. Each application supplies an optimized **Author** reference alongside **Direct**, **Keys** and the earlier **Map**.

## Check an archived run

Use a trusted archive of the repository and run these commands in `benchmarks/accelerator/portable-map/`. Keep the adjacent [first-maps](../first-maps/) directory. The standard library is sufficient. The self-test uses temporary synthetic programs and artificial clocks. Offline verification and table generation never import the competing programs.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify probes313.json probes315.json dev313.json dev315.json confirm313.json confirm315.json
python3 -I -B -S tables.py --development --check DEVELOPMENT.md
python3 -I -B -S tables.py --check RESULTS.md
~~~

A selection check recomputes the combined development time and order directly from both recordings. Checking confirmation also checks that selection, the probe records, both job registrations and the sources they depend on. To inspect every call of a scheduled entry, use `tables.py --jobs CODE`, replacing `CODE` with its spreadsheet slot. Add `--development` for the first round.

To execute the reviewed programs again without timing, replay their checks and first calls. Prefer the original interpreter builds and environment. Replay regenerates the complete batches and their independent answers. It verifies callback results and failure classifications. It cannot verify physical elapsed times.

~~~sh
export PYTHONHASHSEED=284193
python3.13 -B -S driver.py --replay probes313.json dev313.json confirm313.json
python3.15 -B -S driver.py --replay probes315.json dev315.json confirm315.json
~~~

## Make a new recording

Use a fresh copy with no existing output files in this directory. Keep the earlier `first-maps/sources.json`, `methods.py`, `frozen/first.py` and all 99 `entries/CODE/application.py` files there. The source lock checks that earlier manifest against [74b4da8](https://github.com/hugolikesC/speedups/commit/74b4da8eb803cf6ccd43919784c580735fcefd12). The Map control remains the original `map_once` with SHA-256 `170bcc8245d1fafb16d121a8f2d66fef6d3b4a1cc539def9b4e6ce118aecf9b6`.

Review every candidate before running it. The harness executes trusted Python and provides no sandbox. Append `--reject "CODE=reason"` to the freeze command for each manual exclusion. A missing `entries/CODE/candidate.py` also keeps its slot. Only that file supplies a candidate's timed code. Entry documentation and self-tests stay outside the protocol.

~~~sh
python3 -I -B -S driver.py --freeze
export PYTHONHASHSEED=284193
python3.13 -B -S driver.py --probe --out probes313.json
python3.15 -B -S driver.py --probe --out probes315.json
python3 -I -B -S driver.py --register dev
~~~

Freeze the sources, both probe recordings and development jobs before collecting timings. Use regular GIL-enabled CPython on the same arm64 Mac, one process at a time, with garbage collection enabled. Omit `-I` and `-E` on probes and measurements so the hash seed takes effect. Commands create records and reports exclusively.

~~~sh
export PYTHONHASHSEED=284193
python3.13 -B -S driver.py --measure dev --out dev313.json
python3.15 -B -S driver.py --measure dev --out dev315.json
python3 -I -B -S driver.py --select
python3 -I -B -S tables.py --development --out DEVELOPMENT.md
~~~

Lock the development files and `selection.json` before confirmation. Register and freeze confirmation jobs before starting that pair of measurements. The second stage uses only the fixed picks. If the first pick fails, retain its failure without substituting another entry.

~~~sh
python3 -I -B -S driver.py --register confirm
export PYTHONHASHSEED=284193
python3.13 -B -S driver.py --measure confirm --out confirm313.json
python3.15 -B -S driver.py --measure confirm --out confirm315.json
python3 -I -B -S tables.py --out RESULTS.md
~~~

## Reading the evidence

* `sources.json` records source hashes and review exclusions. Each JSON envelope contains its canonical record and the SHA-256 of that compact sorted JSON payload. Checksums detect drift when compared with trusted files. They do not authenticate authorship.
* Both `probes*.json` files retain all 99 slots. Structural checks precede execution. The examples exercise callback count and first-occurrence order, mixed and hostile inputs, integers sharing a hash, false and empty answers, changing workloads, repeated calls, ordinary errors and `StopIteration`. A failed case on either build removes a slot from both schedules. Manual review remains necessary for purity, storage limits and general behavior.
* `devjobs.json` and `confirmjobs.json` enumerate jobs in spreadsheet, seed, length and shape order. Indices start at zero. Each input is independently constructed from a shuffled pool. Separate conversion of each pool item supplies the expected answer in every position. The job records bind the full input and expected output with SHA-256 of the Python ASCII representation of each tuple.
* Each measurement row repeats both fingerprints. Its `ns` array follows the accompanying `order`. A positive integer means the complete tuple passed length, exact type, value and digest checks. An array holds the elapsed nanoseconds and failure category for a call that raised, changed its input or returned a wrong answer. An import failure has no time. Any failed output removes that entry from both builds of the stage. A failed control makes its corresponding comparison incomplete. The other controls keep their results.
* Per job, the driver sorts methods by a SHA-256 key independent of timing and reverses that order on the second build. It creates new code objects and namespaces from local trusted sources. It binds the callback, reconstructs the supplied input without hashing new text or bytes and collects generation zero before starting the clock. Interpreter singletons can be shared. The clock covers the complete bound operation through its returned tuple. Imports inside a submitted function count. Preparing caller data, loading definitions, disposing of the final answer and checking it are separate. The same process and system can retain library, allocator and operating system state.

## Recording history

The first CPython 3.15 confirmation was stopped during the run after a progress message for 216 jobs. It produced no complete record. We kept the finished 3.13 recording and ran the entire fixed 3.15 schedule again after the pause. No partial observations enter the tables. Both complete recordings passed verification and a separate untimed execution replay. The builds ran at different times on a shared host. The results include every observed long pause within the recorded calls.
