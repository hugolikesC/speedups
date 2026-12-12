# One binary, two file lifetimes and three loading paths

The [earlier experiment](../PLAN.md) gave each native process a new copy
of its shared library. This [follow-up](PLAN.md) separates that choice
from the Python code loading the extension. It reuses the same basket,
request generator, complete ordered answers and independent verification.

## Reproduce

Run from the repository root with ordinary GIL-enabled CPython on macOS
or Linux. Use a trusted local C11 compiler and headers for the current
interpreter. Rebuild for each interpreter. Load only trusted artifacts.

```sh
study=benchmarks/requests/native/startup/load
python3 -I -B -S "$study/trial.py" --check
directory=$(mktemp -d)
binary=$(python3 -B -m speedups.fastqueries "$directory")
python3 -I -B -S "$study/trial.py" --measure new.json --binary "$binary"
python3 -I -B -S "$study/trial.py" --verify new.json
python3 -I -B -S "$study/trial.py" --report new.json
```

`--check` runs 24 fresh processes without timing. It builds in temporary
storage unless `--binary` is supplied. `--measure` requires a new record
path and a prebuilt library. Use `--checkout DIR` to select a trusted
checkout containing the pinned parent study. The optional `--prebuilt FILE`
stages that specific trusted Python helper as `speedups/prebuilt.py`.

## Read the comparison

`plain` recalculates the basket directly. `checked` and `trusted` use the
packaged Python engine. The five native methods use identical binary
bytes. `original` calls `speedups.fastqueries.load`. `prebuilt` calls
`speedups.prebuilt.load_queries`. Each has two arms. `copy` writes a
fresh file per process. `stable` shares one file for the entire experiment.
`direct-stable` inserts the trusted one-file directory into the process
import path and imports the extension directly. The driver gives it no
package files. This diagnostic route skips the public loader checks.

All children run one derived worker. Only its loader branch differs from
the original source, which stays untouched. Each native process checks
the loaded factory's module filename. The parent keeps every artifact
in existence throughout the run, checks all bytes against the original
and requires distinct filesystem identities for the 55 staged files.

The report gives median complete process times over eight rounds after
one excluded warmup per length. A ratio above one means the denominator
was faster. For example, an original-copy/original-stable ratio of two
means that launching with a freshly written copy took twice as long.
Writing that copy is outside the clock. Its effects on subsequent loading
are included. OS and loader caches can be warm or sensitive to
file identity. The experiment cannot identify which mechanism caused
a difference. Results describe a single host and one synthetic stream
with many reusable answers. They cannot predict a different deployment.

## Offline checks

Records retain all 216 observations, including warmups, as
`[method, ns, bytes, sha256, file_id]`. A null ID means there was no
extension. Zero identifies the shared file. IDs 1–54 identify successive
fresh copies. `verify(data)` checks the exact method schedule, artifact
assignments, study hashes and expected output signatures. It requires
the study and the pinned parent scripts. It uses no compiler or library.

For stricter file matching, pass `--checkout DIR` and `--binary PATH` to
`--verify` or `--report` to compare the corresponding package and binary
fingerprints. These options read those files without loading the native
library. Without the optional files their hashes serve as provenance.
Offline verification cannot independently attest to recorded durations.
