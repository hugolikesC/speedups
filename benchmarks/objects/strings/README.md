# String paths for the flat UTF-8 writer

This experimental variant of [A](../A/README.md) keeps its stateless interface. Call `_fastobjects.make()`, then `writer.encode(record)`. A plain dictionary with plain string keys and Unicode scalar strings, signed 64-bit plain integers, booleans or null as values produces one immutable compact UTF-8 JSON object in insertion order. There is no trailing newline. Keep inputs stable and use one caller per operation. A caller may change the entire dictionary between calls. `clear()` returns `None`.

## Changes

* **Bulk scans.** Three independent reductions test 32 bytes for ASCII controls, double quotes and backslashes. A successful block copies at once. A failed block falls back to the existing 8-byte test, then a bounded expansion. The compiler can vectorize the reductions. No specific instruction set or alignment is required. The length argument passed by address to CPython is distinct from the local loop counter.
* **Mixed escapes.** A 3 KiB read-only table maps an input byte to a packet with a width of one, two or six bytes. Copy eight bytes, advance by the real width and let the next write overwrite unused bytes. A suspect group expands at most eight input bytes before the plain scan can resume. Tiny compact ASCII fields use packets immediately if space allows.
* **Unicode.** Extra entries in the same table convert high Latin-1 code points to two UTF-8 bytes. These entries are separate from raw bytes of an already validated UTF-8 view. Compact non-ASCII keys up to eight code points and values up to sixteen take the direct path. Wider characters use checked scalar conversion. Longer strings use CPython's strict UTF-8 view. A key may recur across records, so the writer starts using this reusable view sooner for keys. Fresh keys of nine to sixteen code points can pay an additional allocation. CPython may keep a UTF-8 representation on the original string. The writer retains no payload.

**Bounds.** Every quoted field leaves space for a colon, the longest signed integer and a comma. Before expanding `k` bytes, reserve the remaining raw length, five more bytes per expanded input byte, one closing quote and this 22-byte allowance. Direct scalar writes reserve at most six output bytes per input character plus punctuation and the same allowance. Thus every packet store, including its unused suffix, fits. Growth preserves only the written prefix. The final bytes object copies exactly the logical output. Scratch space starts at 2 KiB and grows with output size.

The design was calibrated only on small private synthetic strings. Short fields, cold Unicode strings and compilers without effective vectorization can see little benefit or lose time. The full comparison is separate.

## Build and check

Use a trusted checkout with GIL-enabled CPython 3.10 or later, headers and a C11 compiler on macOS or Linux. Run from `benchmarks/objects`. The archived builder allows only three source directory names. The commands below use its A slot in a fresh temporary tree containing this variant. Existing sources stay unchanged.

```sh
tmp=$(mktemp -d)
mkdir "$tmp/A"
cp build.py "$tmp/build.py"
cp strings/objects.c "$tmp/A/objects.c"
lib=$(python3 -I -B -S "$tmp/build.py" A "$tmp/lib")
python3 -I -B -S -bb -X dev strings/check.py "$lib"
python3 -I -B -S A/check.py "$lib"
python3 -I -B -S -bb -X dev - "$lib" <<'PY'
import sys
sys.path[:0] = ["strings", "G"]
from check import load
import audit
print(audit.exercise(load(sys.argv[1])))
PY
```

The local checker moves escape bytes through word and bulk boundaries, exercises every Latin-1 code point, crosses buffer growth thresholds and checks rejection, recovery and retained replies. It passed 6,936 successful replies and 208 rejection checks on macOS arm64 CPython 3.10, 3.13, 3.14 and 3.15. The original A checker and G audit passed on each interpreter as well. The local checker and G audit also passed an AddressSanitizer and UndefinedBehaviorSanitizer build with a CPython 3.13 launcher linked against the sanitizer runtime and leak detection disabled.
