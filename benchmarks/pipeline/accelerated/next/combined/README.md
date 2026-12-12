# Direct ASCII and checked integers together

This file combines the separate ASCII and digits changes in a standalone
`rows.c`. Build it with the existing `native/build.py` on GIL-enabled CPython
3.10+ with matching development headers and a trusted local compiler. The
extension retains `_fastrows.make(names)`, checked `encode(values)`, `clear()`
and complete immutable sorted JSON lines.

* Printable ASCII labels and changed strings without double quotes or
  backslashes borrow the original data through assembly. Their checked
  lengths include the quotes added at copy time. Controls, escapes and
  non-ASCII strings use the original JSON encoder.
* A patch with a null data pointer holds a checked integer. Its width is
  computed before allocation. The writer emits digit pairs directly into
  the result, committing the cached number only after validation and
  allocation succeed. All changed integers can use the copy-and-overwrite
  path when every replacement preserves its own width. A growing field
  and a shrinking field can cancel in total size but still shift offsets,
  so the test counts new bytes for each resized field separately.
* Any changed string or JSON null takes the general assembly and cleanup
  path. This includes direct ASCII even when no temporary Python string
  is owned. Failure releases both staged fragments and a partially
  prepared last patch, leaving the prior reply usable.

Use a trusted standard `json.encoder` implementation. A writer bound to an
external replacement method dispatches through that method. Modifying the
encoder globals or function bodies in place is outside scope. Escaping a
long string can require another scan, and a changed reply still copies
its full output.

## Check the composition

From the repository root, set `variant` to this directory. The following
uses the same interpreter for compilation and each isolated test.

```sh
variant=/path/to/this/directory
python3 -I -B -S - "$variant" <<'PY'
from pathlib import Path
import shutil, subprocess, sys, tempfile

lab = Path("benchmarks/pipeline/accelerated")
variant = Path(sys.argv[1])
python = [sys.executable, "-I", "-B", "-S", "-X", "dev"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    shutil.copy(variant / "rows.c", root)
    shutil.copy(lab / "native/build.py", root)
    path = subprocess.check_output(
        [*python, root / "build.py", root / "lib"], text=True).strip()
    subprocess.run([*python, lab / "native/check.py", "--load", path], check=True)
    subprocess.run([*python, lab / "audit/check.py", "--module-file", path], check=True)
    subprocess.run([*python, variant / "check.py", path], check=True)
PY
```

All three passed on macOS arm64 with CPython 3.10.22, 3.13.18, 3.14.8 and
3.15.3. The audit covered 813 replies, 133 expected rejections and reference
release per version. The added test interrupts a real tab escape after
staging ASCII and integer changes, exercises reentrancy and numeric
rollback, and checks 1,512 mixed edits per interpreter, each after a
deliberate rejection. It compares exact bytes with compact `json.dumps`
and rechecks old replies after the writer is gone.
