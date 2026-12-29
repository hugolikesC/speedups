# Run a first batch directly from the portable wheel

Use the [standalone launcher](../examples/first_from_wheel.py), Python 3.10 or later with zlib, and a trusted local copy of `speedups_lab-0.21.0-py3-none-any.whl`. No package manager, installation, network connection, unpacking to disk or compiler is needed. The example uses the portable [two-stage map](first.md).

~~~sh
python3 -I -B -S examples/first_from_wheel.py ./speedups_lab-0.21.0-py3-none-any.whl
~~~

Adjust both paths if the files are elsewhere. The launcher verifies the entire 165,720-byte file against SHA-256 `ef7c85a3d6c196252608e3f56304a1bd568a17a106605e06528bdb75ad72550e` before import. Other wheel versions, rebuilds with different bytes and platform wheels are rejected.

Each batch contains six distinct order lines. The first step removes the serial number, normalizes whitespace and folds case. The second produces the display label. The counter in the example observes calls without affecting the answer.

~~~text
Shared labels 6 rows, 2 finish calls
Sea Salt / Green Tea / Sea Salt / Green Tea / Sea Salt / Green Tea
Unique labels 6 rows, 6 finish calls
Sea Salt / Green Tea / Oat Milk / Rye Bread / Olive Oil / Dark Roast
~~~

## What the launcher does

On CPython 3.10 through 3.14, a small `zipimporter` subclass supplies the known filenames for `speedups` and `speedups.first`. This avoids compiling each module just to find its path. The normal importer still reads, compiles and executes both modules. Other interpreters use ordinary ZIP imports. The example removes its search path and temporary finder entries afterward. The imported modules stay in memory for the rest of that process.

Use a fresh, single-threaded interpreter and keep the wheel unchanged at its path throughout the run. The importer reopens the archive after verification. A checksum cannot protect against a file being replaced while the program runs. The flags isolate imports, disable bytecode writes and skip site initialization. This is a demonstration for the pinned pure Python wheel. For a compiled extension, see the [verified native wheel example](../examples/native_from_wheel.md).

## Check the behavior

The [test script](../tools/check_first_from_wheel.py) runs the example and compares the ordinary and selected loaders in fresh processes. It checks answers, import origins and search path cleanup. Six deliberately damaged in-memory copies must fail before package import. The original wheel stays unchanged.

~~~sh
python3 -I -B -S -bb tools/check_first_from_wheel.py ./speedups_lab-0.21.0-py3-none-any.whl
~~~

On one Apple Silicon Mac the following Python audit events occurred for the wheel. Each run includes one open for the checksum. Only two modules executed in every case.

| CPython versions checked | Loader | Source compilations | Wheel opens |
| --- | --- | ---: | ---: |
| 3.10.22, 3.11.17, 3.12.15, 3.13.18, 3.14.8 | Ordinary | 4 | 6 |
| Same five builds | Selected | 2 | 4 |
| 3.15.3 | Both paths use ordinary imports | 2 | 4 |

These counts describe import work. They are sensitive to interpreter implementation and say nothing about elapsed time. Every launch still reads and hashes the entire wheel. The shared-label case saves four calls to the final step. The unique-label control saves none.
