# First use without a local build

[Choose a first-run tool](first-run.md) for a single command, a packet of ready requests or in-process Python calculations.

The [0.38.0 release](https://github.com/hugolikesC/speedups/releases/tag/v0.38.0) has a portable Python wheel and optional wheels for standard GIL-enabled CPython 3.10 through 3.15 on Apple Silicon. Each platform wheel contains the same Python package plus three compiled extensions. Use `speedups._frontier` via [rank_columns_bundled](columns.md) for ordering by column numbers, functions or both. Use `speedups._rankbuckets` via [rank_bundled](order.md) for stable two-key ordering. Use `speedups._fused` for [one transformation or two successive steps](first.md) and [an integer program](first-integers.md). Other optional extensions still require local builds.

All seven wheels include [the Python loop wrapper](loops.md), [the formula reader](formula.md), [grid totals](grid.md), [paired schedules](paired.md), [tiered charges](tiered.md), [rounded totals](rounded.md), [conditional sums and load histograms](conditional.md), [weighted walks](walk.md), [nested range sums](range-sums.md), [repeated integer updates](periodic.md) and the [query and grouped sum interface](sums.md). The new calculations use the same Python code on each platform. The optional compiled ranking and mapping extensions serve their original operations.

## Run a job without installation

For [ranking](order.md), put the [portable file](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/speedups_order.py) beside your script and use `from speedups_order import rank_once`.

The [single Python file](../examples/drop-in/README.md) contains the two portable map functions. Put it beside your program. It requires no wheel and performs no imports of its own. If a trusted wheel is already available locally, the [portable example](first-from-wheel.md) reads source directly from the archive and the [native example](../examples/native_from_wheel.md) loads three verified files in a temporary directory. The latter requires a matching interpreter and machine. Both examples are specific to the 0.21.0 release. Each new process pays for checking the file and loading its code.

[Download the 5,636-byte file](https://github.com/hugolikesC/speedups/releases/download/v0.21.0/speedups_first.py) or [explore the measurements offline](https://github.com/hugolikesC/speedups/releases/download/v0.21.0/two-stage.html). On a 131,072-record catalogue with 128 shared labels the local file beat direct evaluation from process launch by 1.44× and 1.60× on CPython 3.13 and 3.15. A simple dictionary finished sooner by median on both. With unique labels, direct evaluation beat the file in all ten large-batch pairs. [See the measurements and the cost of verification](../benchmarks/accelerator/no-install/RESULTS.md).

## Pick a wheel

Start outside the source checkout in a fresh virtual environment. These commands ask pip to look only at the files on this release. Pip chooses a compatible platform wheel when it finds one and otherwise has the portable wheel available.

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install --no-index --find-links https://github.com/hugolikesC/speedups/releases/expanded_assets/v0.38.0 speedups-lab==0.38.0
.venv/bin/python -m speedups first
~~~

For a guaranteed portable install on any supported system use the [Python-only wheel](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/speedups_lab-0.38.0-py3-none-any.whl). On Windows use `.venv\Scripts\python.exe` for the environment's interpreter. The portable and native packages have the same distribution name and version. Use a fresh environment when switching. An existing installation of that version already satisfies the requirement.

To select the binary explicitly, choose the matching minor version of **arm64** CPython. These are thin arm64 builds targeting macOS 11 or later. Availability of a matching Python installation and macOS release also matters. The binaries were tested on one Apple Silicon Mac. They have ad-hoc linker signatures and carry no Developer ID or notarization claim. Each includes the C source.

- [CPython 3.10](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/speedups_lab-0.38.0-cp310-cp310-macosx_11_0_arm64.whl)
- [CPython 3.11](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/speedups_lab-0.38.0-cp311-cp311-macosx_11_0_arm64.whl)
- [CPython 3.12](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/speedups_lab-0.38.0-cp312-cp312-macosx_11_0_arm64.whl)
- [CPython 3.13](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/speedups_lab-0.38.0-cp313-cp313-macosx_11_0_arm64.whl)
- [CPython 3.14](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/speedups_lab-0.38.0-cp314-cp314-macosx_11_0_arm64.whl)
- [CPython 3.15](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/speedups_lab-0.38.0-cp315-cp315-macosx_11_0_arm64.whl)

If installing from a local download, verify the file against [SHA256SUMS](https://github.com/hugolikesC/speedups/releases/download/v0.38.0/SHA256SUMS) and install the matching filename using `python -m pip install --no-index ./FILENAME.whl`. Always use a trusted package. Importing a native extension runs machine code.

## Use the installed extensions

Run `.venv/bin/python -m speedups first --bundled` for a complete local example with no compilation, profile or training. It checks all transformed labels and the final positions. Normal calls stay portable unless you explicitly select the packaged binary. You can use the native map and a fresh integer job independently.

~~~python
from speedups.first import map_bundled, map_stages_bundled
from speedups.accelerator import Accelerator
from speedups.order import rank_bundled

rows = ((2, "Z"), (1, "A"), (2, "B"))
assert rank_bundled(rows, lambda r: r[0], lambda r: r[1], 2) == (rows[1], rows[2])

labels = ("  Blue", "RED ", "  Blue") * 1000
assert map_bundled(str.strip, labels) == ("Blue", "RED", "Blue") * 1000

records = ("XL/11", "SM/12", "XL/13")
assert map_stages_bundled(lambda r: r[:2], str.lower, records) == ("xl", "sm", "xl")

engine = Accelerator.from_bundled()
assert engine.rank_columns(rows, 0, 1, limit=2) == (rows[1], rows[2])
job = ((), (((), (-10, 2, 3, -10)),))
assert engine.first_integers(abs, int, job, k=2) == ((0, 3),)
~~~

Use `map_once`, `map_stages` and `Accelerator()` if you need the same code to run without the extension. A missing binary raises `ImportError` for explicit native calls. The loader never downloads, builds or silently substitutes a different binary. The callback must be pure, with immutable results. No previous batch is required. Each single-use call pays for its own reuse decisions and output storage. Short or mostly unique inputs may be quicker with a direct loop.

## Reproduce the build

Use a trusted checkout of the tag, a matching Python interpreter and headers, Apple command-line developer tools, and the matching portable wheel. Set `PURE` to the portable filename and `NATIVE` to the generated path for the current interpreter. Choose a new output directory. The installer check uses an offline environment.

~~~sh
python3 -I -B -S tools/build_native_wheel.py "$PURE" --outdir dist-native --require-api
python3 -I -B -S tools/check_native_wheel.py "$PURE" "$NATIVE" --rebuild --install --require-api
python3 -I -B -S tools/test_native_wheel.py "$PURE" "$NATIVE"
~~~

[The builder](../tools/build_native_wheel.py) compiles twice in separate directories, requires identical output and writes a new wheel only after inspection. [The checker](../tools/check_native_wheel.py) checks package files, metadata, member hashes, Mach-O headers, dependencies and signatures. It executes trusted binaries and accepts an expected archive hash with `--sha256`. [The negative checks](../tools/test_native_wheel.py) exercise malformed archives. A different compiler, SDK or Python build may produce different bytes.
