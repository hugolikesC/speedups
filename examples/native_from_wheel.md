# Use a trusted local native wheel for one job

[The standalone example](native_from_wheel.py) runs the two bundled map APIs without installing Speedups. It needs a trusted, unchanged 0.21.0 native release wheel, regular GIL-enabled arm64 CPython 3.10 through 3.15 and macOS 11 or later. No pip, network, compiler or existing Speedups installation is required.

For example, put the CPython 3.13 wheel and the script in the same directory and run these commands there.

```sh
WHEEL=speedups_lab-0.21.0-cp313-cp313-macosx_11_0_arm64.whl
python3.13 -I -B -S native_from_wheel.py "$WHEEL"
python3.13 -I -B -S native_from_wheel.py "$WHEEL" stages
python3.13 -I -B -S native_from_wheel.py "$WHEEL" map
```

Choose the matching interpreter and wheel name for another supported Python version. Keep the original filename and supply a regular local file. `-I` isolates Python from the working directory and Python environment variables, `-B` prevents bytecode writes and `-S` skips site initialization. All three flags are required.

The default runs `map_stages_bundled` first and `map_bundled` second with one shared load. Each single-job command starts a fresh process so either API can run first. The stages example extracts a product label from each distinct catalogue record. The map example starts with the repeated labels directly. Both canonicalize the labels and check all 8,192 ordered replies against expected values. The examples use synthetic data only.

The two controls use the same jobs and expected values without opening a wheel. Direct applies each transformation to every item. Keys makes a fresh dictionary and transforms each distinct label once.

```sh
python3.13 -I -B -S native_from_wheel.py direct
python3.13 -I -B -S native_from_wheel.py keys
```

## Use the loader in a trusted one-shot program

The Python interface is `run_with_wheel(path, callback)`. The loader passes the verified `speedups.first` module to the callback once. Use the following in a local copy of the script in place of the demonstration entry point. Keep the function definitions above it.

```python
def calculate(api):
    rows = ("Blue XL\t1", "Red\t2", "Blue XL\t3")
    return api.map_stages_bundled(
        lambda row: row.partition("\t")[0], str.casefold, rows
    )

if __name__ == "__main__":
    print(run_with_wheel(sys.argv[1], calculate))
```

Return complete values from the callback. Keep functions pure and use immutable results. The temporary package files and module registrations are removed before the caller receives the result or a callback exception. Native code may remain mapped until the process exits. Use a fresh single-threaded process. Avoid returning modules, generators or callbacks that need the temporary files.

## Trust and limits

Review the script and obtain the wheel from a trusted release. The script contains SHA-256 values for the six native wheels and the portable wheel. It rejects the portable wheel, unknown filenames, symlinks, an incompatible interpreter, a prior Speedups import or a changed native archive. A rebuilt wheel with the same filename will fail verification if its bytes differ. The script never falls back silently.

The loader reads a bounded snapshot and checks its full SHA-256 before opening that same snapshot as a ZIP. It writes only `__init__.py`, `first.py` and the matching `_fused` extension in a private temporary directory. It loads those exact file locations without adding a search path. An interrupted or killed process can leave temporary files behind. Use a trusted local temporary filesystem that permits native loading.

A checksum does not authenticate the script containing it. Python and native code execute with your permissions. Use only trusted code, including any callback you write. This example avoids package installation. It still pays for verifying the wheel, staging, loading and cleanup. It makes no claim that these costs are lower than a direct loop for a particular job.

## Offline checks

Place [the check script](check_native_from_wheel.py) beside the loader. With all seven original wheels in `RELEASE_DIR`, run both commands on the interpreter you want to check.

```sh
python3.13 -I -B -S check_native_from_wheel.py "$RELEASE_DIR"
python3.13 -I -B -S check_native_from_wheel.py "$RELEASE_DIR" --callback-failure
```

The checks cover the seven archive hashes, incompatible platforms, ABI and wheel mismatches, corrupted copies, output equivalence with both controls and cleanup on normal return and callback failure.
