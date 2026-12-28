# Repeat the fixed H comparison

This follows the [repeat plan](PLAN.md) on the same 22 synthetic streams
and two public file histories used in the [original trial](../README.md).
It asks how the ratios vary across fresh interpreters and input orders.
There is no new holdout or algorithm selection. Keep the original trial,
including its source and data files, intact.

## Reproduce

Run from this directory in a trusted checkout using the standard library.
Set the command names to match your local regular GIL-enabled CPython
installations. A saved record can be checked on another Python 3.10+
runtime. Verification reads Python source from this checkout.

```sh
py13=python3.13
py15=python3.15
export PYTHONHASHSEED=280173
python3 -B check.py
"$py13" -B paired.py --verify py313.json
"$py15" -B paired.py --verify py315.json
"$py13" -B paired.py --replay py313.json
"$py15" -B paired.py --replay py315.json
python3 -B tables.py
```

The standalone check uses toy edits and scripted clock readings. Pass
`--replay` to `check.py` to exercise the original data once even without
a new recording. Record verification checks the plan and source hashes,
the original H selection, all archived input, answer and work evidence,
worker order, clock shape and checksums. Replay also regenerates every
reference and work count, then runs each of the four editors once on
each stream without clocks. Retained replies and each current value must
match the original validator's exact `summary_bytes`.

## Make new recordings

Start in a copy without `py313.json`, `py315.json` or `RESULTS.md` in
this directory. Leave the original records in the parent directory.
Use the environment above, avoid `-I`, `-E` and `-O`, and run one
measurement at a time. File output requires a fresh path.

```sh
"$py13" -B paired.py --measure --out py313.json
"$py15" -B paired.py --measure --out py315.json
python3 -B tables.py --out RESULTS.md
```

The parent checks both original runtime records and recomputes the
four editors' scan and merge accounting once. It sends canonical answer
bytes to six sequential fresh workers. Each worker regenerates the full
inputs and verifies their digests. Timed passes create a new editor,
retain the initial answer and all edit replies, and release the editor
before stopping. The first checkpoint includes construction and the
initial value. All answer checks, preparation and accounting are outside
the clocks. The JSON stores full and first-reply nanoseconds in that
order, with the excluded warmup separate.

Each worker pair visits both groups as contiguous blocks in exactly
reversed stream order. Within a block, rank streams by a digest of
the pair number, group and key. Each stream runs a four-row Williams
square after warmup. The 24 permutations of the four rows each occur
once per worker. A stream visits six distinct row orders. Each method
occupies every position once and follows every other method once per
measured square.

Tables give the median and range of the six worker geometric means and
the six ratios of sums, separately for each group, runtime and checkpoint.
The per-stream rows identify every worker where H lost. Workers share a
machine and the same inputs. Checksum agreement cannot authenticate the
clock readings, demonstrate hardware portability or establish a gain
on a new application.
