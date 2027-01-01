# Direct launch for Python on macOS

A small CPython extension for running one trusted command and collecting its exit status, standard output and standard error. It starts a real process every time. There is no shell, daemon, cached result or warmup phase.

[Results and tradeoffs](RESULTS.md) · [Short account](SUMMARY.md) · [Main tables](TABLES.md) · [Standard launcher already loaded](ready/TABLES.md)

## Try it locally

A [Mac ARM64 download](https://github.com/hugolikesC/speedups/releases/tag/directlaunch-v0.1.0) contains a separate native module for each regular CPython version from 3.10 through 3.15, targeting macOS 27.2 or later. These builds are ad hoc signed and unnotarized. Test them with `python3 -IBS -bb check.py .` from the extracted folder. The commands below build the same interface from source.

Use an ARM64 Mac with a C compiler, matching Python headers and a GIL-enabled CPython from 3.10 through 3.15. From this folder, use the same interpreter to build, test and run. Choose an empty, trusted output directory. No administrator access or package installation is needed.

~~~sh
python3 -IBS -bb build.py local
python3 -IBS -bb check.py local
~~~

~~~python
import sys
sys.path.insert(0, "local")
import direct_launch

status, out, err = direct_launch.run(["/usr/bin/printf", "%s", "hello world"])
assert (status, out, err) == (0, b"hello world", b"")
~~~

The local binary is specific to the Python version and machine. Use a separate build for each interpreter. To use it in a project, put the built extension in the same trusted import directory as the caller. Remove that file to remove the extension.

[Compare all three ways of running FirstStep](THREE.md) before deciding whether a separate command is needed.

## Check both downloads together

After checking the SHA-256 digests of the [Direct Launch](https://github.com/hugolikesC/speedups/releases/tag/directlaunch-v0.1.0) and [FirstStep](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.3.0) Mac bundles, extract them to trusted directories. Run the [paired example](combined.py) from this folder with the two resulting paths.

~~~sh
python3 -IBS -bb combined.py /path/to/direct-launch-0.1.0-macos-arm64 /path/to/firststep-0.3.0-macos-arm64
~~~

The example checks a million readings, including one unusual reading. It compares the in-process result, the standalone command launched as a child and a separate arithmetic calculation. The expected final level is 1,600,005 and the cumulative total is 680,003,800,000. The scanner checks both regions and skips 999,993 ordinary updates. This verifies interoperability. It does not multiply the speed ratios of the two studies.

## Contract

- Pass one plain list or tuple of 1 to 4,096 arguments. Each must be a plain string or bytes object. Use an absolute executable path and no embedded NUL. Arguments are literal. There is no shell processing or search through PATH.
- The child inherits the current directory and environment. Standard input reads from the null device. Both output streams are captured separately as bytes. A negative return code records a terminating signal. A nonzero exit is returned normally. A launch failure raises an OS error.
- Use a single-threaded parent with the three standard descriptors open, ordinary signal handling and no competing child reaper. The module defaults all other descriptors to closed in the child and enables only the specified streams. The normal `subprocess.Popen` audit event is emitted before launch.
- Each stream is bounded at 8 MiB. A larger response is drained and discarded before raising `OverflowError`. The caller must be able to wait for the process and all writers to finish. There is no timeout. Python signal handling can wait until completion. Use trusted, finite jobs only. Programs requiring interaction, timeouts, streaming, custom environment settings, extra inherited files or a different working directory need a different interface.

## Reproduce the study

For each measured Python version build the module into `local`. Get the [FirstStep 0.3.0 Mac bundle](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.3.0) and check its SHA-256. Provide the absolute path to its extracted executable as `ENGINE`. The runner verifies the original measurement fingerprint. Keep a full checkout for the four FirstStep inputs.

~~~sh
export LC_ALL=C
python3 -IBS -bb study.py local "$ENGINE" new-records 1
python3 -IBS -bb study.py local "$ENGINE" new-records 2
~~~

Under CPython 3.15 also run the comparison with the standard library already present.

~~~sh
python3 -IBS -bb ready/repeat.py local "$ENGINE" new-ready-records 1
python3 -IBS -bb ready/repeat.py local "$ENGINE" new-ready-records 2
~~~

For a portable check of the recorded inputs, schedules, time fields, output fingerprints and all table entries, run `python3 -IBS -bb audit.py verify`. This rechecks the published records offline. Rerunning the timings requires the Mac platform and tools above.
