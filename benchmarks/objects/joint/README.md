# Joint flat UTF-8 writer

This candidate combines the [string paths](../strings/README.md) and [bounded scratch allocator](../reuse/README.md) derived from [A](../A/README.md). The native entry point stays `_fastobjects.make()`. Call `writer.encode(record)` on an exact dict with ordinary string keys and values restricted to plain strings, signed 64-bit plain integers, booleans and `None`. Strings must contain Unicode scalars. The reply is immutable compact UTF-8 JSON in insertion order, with no final newline. Keys, order and values may change between calls. Use a single caller and keep inputs stable for the entire operation.

## How the two changes interact

The string path tests 32-byte runs with three independent reductions, then checks eight-byte words and a short tail. Suspect words expand using a read-only table. A packet store copies eight bytes and advances by the true output length, from one to six bytes. The reserved closing quote and 22-byte scalar allowance keep the unused suffix inside scratch. Further writes may overwrite it. Only the logical prefix enters the reply.

For UTF-8 strings of at least 256 bytes, the same bulk and word predicates locate a clean prefix. If the prefix reaches 256 bytes, a descriptor records its source, length and insertion offset. The writer emits the quotes and any escaped tail into scratch. The dictionary keeps the strings alive until the function returns. A prefix may end inside a UTF-8 character because the continuation bytes cannot need escaping. Offsets survive scratch relocation. After 64 descriptors the ordinary string path handles the rest of the record.

The finish step checks the sum of logical scratch length and deferred lengths, allocates the exact answer and interleaves scratch segments with direct copies of the prefixes. No descriptor or Python payload survives the call. Short Unicode strings go directly to scratch up to eight code points in keys and sixteen in values. CPython can cache a UTF-8 view on longer input strings. Fresh keys may pay for this allocation.

## Limits

Per call there is a 2 KiB local buffer and space for 64 descriptors. A writer can retain up to 64 KiB of raw heap capacity for reuse. The additional capacity is included in `writer.__sizeof__()`. Over-limit storage, a failed encoding, `writer.clear()` or destruction releases heap scratch. This does not promise erasure. A large escaped record may require temporary space proportional to output size. A long clean region after an early escape still goes through scratch. Extra branches and the final assembly can cost more than they save on some inputs. No study data or timing results were used to combine these methods.

## Reproduce

Use regular GIL-enabled CPython 3.10+ on macOS or Linux, matching headers and a C11 compiler. From `benchmarks/objects/joint` this example builds a trusted source in temporary storage and runs the local check.

```sh
python3 -I -B -S - <<'PY'
from pathlib import Path
import shlex, subprocess, sys, sysconfig, tempfile
cc = shlex.split(sysconfig.get_config_var("CC") or "cc")
flags = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
flags += ["-I" + sysconfig.get_path(k) for k in ("include", "platinclude")]
if sys.platform == "darwin":
    sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
    flags += ["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"]
else:
    flags += ["-shared"]
with tempfile.TemporaryDirectory() as tmp:
    so = Path(tmp) / ("_fastobjects" + sysconfig.get_config_var("EXT_SUFFIX"))
    subprocess.run([*cc, *flags, "objects.c", "-o", so], check=True)
    subprocess.run([sys.executable, "-I", "-B", "-S", "-bb", "-X", "dev",
                    "check.py", so], check=True)
PY
```

For an existing trusted build use `python3 -I -B -S check.py PATH_TO_EXTENSION`. This checker tests spillover at the descriptor limit, continuation bytes next to escapes, relocations, retained answers and release after errors. It passed 3,643 valid replies and five rejections on macOS arm64 CPython 3.10, 3.13, 3.14 and 3.15. The A, strings, reuse, edges and G suites also passed on each. All six writer checks passed with AddressSanitizer and UndefinedBehaviorSanitizer on a CPython 3.13 launcher linked to the sanitizer runtime with leak detection disabled.
