# Direct ASCII fields in the native row writer

This `rows.c` drops into the frozen `native/build.py` and keeps the
`_fastrows.make(names)`, `encode(values)` and `clear()` interface. It targets
regular GIL-enabled CPython 3.10+ and the existing macOS/Linux C11 build.
The code uses the full CPython API. Rebuild for each Python version.

During layout construction and each changed string, check for an exact,
ready ASCII string. Printable bytes 32–126 except double quote and
backslash need only enclosing quotes. Stage their original address and the
checked length including two quotes. Copy them directly into the final
layout or reply with no temporary quoted Python string. The input tuple
keeps values alive throughout assembly. Label construction retains the
names until the layout copy finishes. Staged pointers are cleared after use.

Short strings use a scalar test. For eight bytes or more, `memcpy` reads a
word at a time without alignment assumptions. Each byte starts below 128.
Adding 96 sets its high bit for bytes at least 32. Adding one detects DEL.
XOR with either excluded value, followed by adding 127, sets the high bit
for a mismatch. No lane exceeds 254, so carries never cross byte boundaries.
A final in-bounds word can overlap the preceding one.

Other strings use the original bound JSON encoder. The direct route requires
the first recognized Python method from the standard `json.encoder` globals
and keeps that function identity per module. Writers bound to a replacement
method take the original dispatch path, including its exceptions. This
assumes a trusted standard library. Rewriting function bodies or encoder
globals in place is outside scope. An escape near the end of a long string
can cause a scan followed by normal quoting.

## Check locally

From the checkout root, point `variant` at this directory. The checks use
only local temporary builds and synthetic values.

```sh
variant=/path/to/this/directory
python3 -I -B -S - "$variant" <<'PY'
from pathlib import Path
import shutil, subprocess, sys, tempfile

lab = Path("benchmarks/pipeline/accelerated")
python = [sys.executable, "-I", "-B", "-S", "-X", "dev"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    shutil.copy(Path(sys.argv[1]) / "rows.c", root)
    shutil.copy(lab / "native/build.py", root)
    path = subprocess.check_output(
        [*python, root / "build.py", root / "lib"], text=True).strip()
    subprocess.run([*python, lab / "native/check.py", "--load", path], check=True)
    subprocess.run([*python, lab / "audit/check.py", "--module-file", path], check=True)
PY
```

Both suites passed on macOS arm64 with CPython 3.10.22, 3.13.18, 3.14.8
and 3.15.3. The audit checked 813 replies, 133 rejected calls and reference
release per version. Separate development checks compared 34,816 positional
ASCII edits per version to compact `json.dumps`, tracked fallback calls,
and tested a replacement installed before the first writer. A standalone
C harness checked the extracted classifier under AddressSanitizer and
UndefinedBehaviorSanitizer on 1,385,872 inputs, including unaligned tails
and all pairs of adjacent seven-bit values. Sanitizer coverage was confined
to the classifier. No Linux build or speed claim is implied.
