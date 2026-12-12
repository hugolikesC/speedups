# Traced allocations for complete JSON rows

`memory.py` checks every reply while measuring allocations on GIL-enabled CPython 3.10 or newer. It generates its own data. Run it in a new process with a trusted `_fastrows` extension built for that interpreter.

```sh
python3 -I -B -S memory.py "$extension"
```

To include a C source digest, set `native` to the directory containing the matching `build.py` and `rows.c`. Choose a new or empty build directory.

```sh
extension=$(python3 -I -B -S "$native/build.py" probe-build)
python3 -I -B -S memory.py "$extension" --source "$native/rows.c"
```

Standard output contains one JSON object with the Python version, pointer width, probe source SHA-256 and extension binary SHA-256. The optional `extension_source_sha256` hashes the file supplied with `--source`. It is null without that option. A binary alone cannot establish the identity of its source. No paths or timings appear in the report.

## Comparisons

Each width has permuted labels, positive and negative integers, escaped text and alternating `None` and `"ok"`. Every method must return plain bytes identical to a full compact ASCII JSON encoding of the sorted label and value pairs with one trailing newline.

* `native` uses the supplied extension.
* `sorted_json` sorts and runs `json.dumps` on every frame.
* `fixed_buffer` puts escaped prefixes in one byte string and stores column indices and prefix ends in two unsigned integer arrays. It rebuilds the reply in `io.BytesIO` without caching previous inputs or replies. Both Python comparisons assume valid generated scalars.

## Reading the measurements

Each method and width gets three separate traces. Labels, reference answers and numeric sample storage exist before tracing. The probe disables automatic collection during each trace, resets the peak before each operation or block and collects explicitly at boundaries. Each measurement is in bytes.

| Field | Meaning |
| --- | --- |
| `peak` | Highest total traced allocation in the current step, including earlier live state |
| `extra_peak` | Peak minus the preceding retained count, starting at zero |
| `with_reply` | Current traced allocation immediately after an individual encode while its result is held |
| `retained` | Current traced allocation after dropping the caller's reply and running a full collection |
| `retained_growth` | Last stream checkpoint minus the first, before clearing |

In `calls`, inputs exist before tracing. The sequence constructs one writer, encodes the initial tuple, repeats the same tuple and an equal fresh tuple, changes one integer, then changes all fields. A single string expands to 2,048 emoji and shrinks again. The probe clears the writer, verifies another reply, drops the writer and measures a one-shot construction plus encode. The caller's prebuilt inputs are excluded even when the writer holds a reference.

In `reused_stream` and `fresh_stream`, each new tuple is built **inside** the trace. All fields change and every reply has the same length. Caller references are dropped immediately. The first series keeps one writer through all blocks, then measures clear and destruction. The second drops each writer after one call. Numeric keys are cumulative frame counts. Peaks cover the interval since the previous checkpoint, including input generation. The runs cover 512, 128 and 32 frames at widths 16, 256 and 4,096 respectively.

## Example from the original extension

One 64-bit CPython 3.15.0 run used `rows.c` with SHA-256 `2d19ac38428d860c4005cbb0317197750478818f99ee4e3d9134d4227ccae7cd`. The 4,096-field reply occupied 117,762 bytes. These figures come from `calls`.

| Method | Construction peak | Retained after initial | Extra peak on repeat | Extra peak on sparse edit | Total peak on dense edit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 878,590 | 544,225 | 0 | 117,795 | 770,564 |
| Sorted JSON | 40 | 40 | 649,648 | 649,648 | 649,688 |
| Fixed buffer | 196,784 | 99,156 | 132,352 | 132,352 | 231,508 |

The native writer had the smallest extra peak on repeats and sparse edits. The packed Python layout had the lowest total peak on dense edits. Setup matters here. For an initial reply on a newly constructed writer, take the larger of the construction and initial encode peaks, or inspect `one_shot` for a disposable writer.

With generated inputs included, the reused native writer retained 721,425 bytes at frames 1, 8 and 32. Clearing reduced that to 426,430 bytes. In three processes using the same binary, retained growth between frames 1 and 32 with fresh native writers measured 938, 2,007 and 2,470 bytes. The separate `native_empty_fresh` control also saw growth when constructing and dropping writers for empty tuples.

`tracemalloc` sees tracked allocations, including the original extension's Python-managed scratch buffers. It excludes process RSS, memory allocated before tracing and untracked native allocations. Interpreter caches and the probe itself may contribute to small residuals. Finite checkpoints cannot establish a leak or guarantee bounded space. The results describe memory use only.
