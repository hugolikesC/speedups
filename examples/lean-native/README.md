# Load two native helpers from a verified release wheel

The [standalone launcher](lean_native_from_wheel.py) serves one job from a trusted local Speedups 0.21.0 native wheel. It avoids installation and the general ZIP reader on the first call. It accepts only the six exact native release files on regular GIL-enabled, non-debug arm64 CPython 3.10–3.15 on macOS 11 or later. The matching interpreter must run natively on Apple Silicon.

## Try it

Run in this folder with the original wheel filename. For another Python version use the matching wheel and interpreter.

```sh
WHEEL=speedups_lab-0.21.0-cp313-cp313-macosx_11_0_arm64.whl
python3.13 -I -B -S lean_native_from_wheel.py "$WHEEL"
python3.13 -I -B -S lean_native_from_wheel.py "$WHEEL" stages
python3.13 -I -B -S lean_native_from_wheel.py "$WHEEL" map
python3.13 -I -B -S lean_native_from_wheel.py direct
python3.13 -I -B -S lean_native_from_wheel.py keys
```

The first command calls `map_stages_bundled` and then `map_bundled` after one load. The next two commands make each API the first operation in a separate process. Each example checks 8,192 synthetic answers. The two controls use a direct loop or a dictionary without a wheel. The three interpreter flags provide isolation, disable bytecode writes and skip site initialization. No pip, network or system compiler is needed.

The programmatic interface is the same as the [original example](../native_from_wheel.py). `run_with_wheel(path, callback)` calls a trusted callback once with the verified `speedups.first` module. The callback can use either of the bundled helpers. Return complete answers. Use a fresh single-threaded interpreter for each job. In a trusted local copy, replace the demonstration entry point with code such as the following.

```python
def calculate(api):
    records = ("Blue XL\t001", "Red\t002", "Blue XL\t003")
    return api.map_stages_bundled(
        lambda row: row.partition("\t")[0], str.casefold, records
    )

if __name__ == "__main__":
    print(run_with_wheel(sys.argv[1], calculate))
```

## What changed

1. The interpreter reports its architecture, release, ABI flags, preferred extension suffix and GIL state directly. This avoids initializing `sysconfig`. Two import helpers are already available in CPython's frozen bootstrap modules. The checks confirm that they are the same functions exposed by `importlib.util` on each supported build.
2. Read one bounded snapshot from a regular file. Verify the complete release filename, size and SHA-256 before consuming any compressed member. The original release files fix the offsets, compressed lengths and exact decoded contents. Decode only three raw DEFLATE streams with `zlib`. Check each stream's end, size and SHA-256. Never reopen the wheel to load code. The portable release is recognized and rejected for native use.
3. Keep the two authenticated Python sources in memory. Their module origins are virtual paths. Write the authenticated native extension unchanged to one exclusive private file. Load it by its explicit path through CPython's normal extension loader. The operating system's native loading and signing checks still apply.
4. The loader opens the temporary parent, checks ownership and permissions and uses macOS `F_GETPATH` to obtain its canonical path. It creates a randomized private directory relative to the open descriptor. Only this job uses it. On return or exception the launcher removes the module registrations and the temporary file and directory. A forced process termination can leave files behind. Native code can remain mapped until exit.

Use a trusted local filesystem that permits native loading. If set, `TMPDIR` must be absolute and owned by the current user or root. Group- or world-writable parents must be sticky. The script refuses mismatched wheels, symlinks, an unsupported interpreter and an already loaded Speedups package. It has no silent fallback. These constraints deliberately limit the shortcut to these specific artifacts. Any changed wheel needs a separate review.

A hash pins the wheel bytes to the trusted launcher. It cannot authenticate the launcher itself. Review the launcher and use only trusted release files and callbacks. The callback runs with your permissions. This example does not change the native extension, disable system checks or install a package.

## Fresh-process operation counts

[Raw records](imports.json) compare the original launcher with this one using the same wheel per Python build. Each cell gives original → alternate. These are operation counts. They do not estimate time or imply a proportional latency improvement.

| CPython | Added module names | Read-open events | Write-open events | Import events | Exec events |
| --- | --- | --- | --- | --- | --- |
| 3.10.22 | 71 → 10 | 77 → 6 | 4 → 1 | 71 → 8 | 53 → 5 |
| 3.11.17 | 71 → 10 | 48 → 4 | 4 → 1 | 72 → 8 | 54 → 5 |
| 3.12.15 | 73 → 10 | 90 → 5 | 4 → 1 | 75 → 8 | 56 → 5 |
| 3.13.18 | 75 → 10 | 90 → 5 | 4 → 1 | 88 → 12 | 53 → 5 |
| 3.14.8 | 86 → 10 | 53 → 4 | 4 → 1 | 101 → 12 | 59 → 5 |
| 3.15.3 | 87 → 10 | 52 → 4 | 4 → 1 | 103 → 12 | 59 → 5 |

The [probe](count_native_imports.py) launches each script in a separate isolated process. It records the union of new `sys.modules` names seen after script execution, during the callback and after cleanup, relative to the initial interpreter. It runs both native helpers on 128 synthetic values. It also counts CPython audit events from opening the script through cleanup. Read and write counts refer to attempts to open paths, including bytecode lookups and temporary directory probes. Wrapping an existing file descriptor is recorded separately. These are interpreter events and do not enumerate kernel operations or physical disk reads. Standard library packaging and bytecode availability can change the counts.

## Reproduce the checks

Set `RELEASE_DIR` to the folder containing all seven original release wheels. Keep the original loader at `../native_from_wheel.py` or pass its path to each command with `--original`. The launcher itself is self-contained. The supporting scripts use the original loader to check provenance.

```sh
python3.13 -I -B -S native_manifest.py "$RELEASE_DIR" --check lean_native_from_wheel.py
python3.13 -I -B -S check_lean_native.py "$RELEASE_DIR"
python3.13 -I -B -S check_lean_native.py "$RELEASE_DIR" --callback-failure
python3.13 -I -B -S count_native_imports.py "$RELEASE_DIR" --out new-counts.json
```

[Manifest generation](native_manifest.py) checks the original launcher's pinned digest and reads its seven archive hashes without executing it. It verifies each local file before using the ordinary ZIP reader to reproduce all eighteen native-wheel members, local offsets and decoded digests. Omit `--check` to print the deterministic embedded table. The [checks](check_lean_native.py) cover ABI and platform mismatches, nonregular input, damaged archives and descriptors, directory permissions, both APIs, both controls and failure cleanup.

The operation probe defaults to its own interpreter. To collect multiple builds, append `--python python3.10 python3.11 python3.12 python3.13 python3.14 python3.15` using locally available interpreter names or absolute paths. No task in this directory records elapsed time.
