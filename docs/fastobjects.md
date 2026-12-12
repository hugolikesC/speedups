# Encode flat dictionaries as UTF-8 JSON

This optional CPython writer produces one compact JSON object per call. Pass an ordinary dictionary with string keys. The order, number and names of fields may change every time. Keys appear in insertion order. The result is immutable UTF-8 bytes with no trailing newline.

Use this for flat records with strings, signed 64-bit integers, booleans and nulls. For floats, arrays, nested objects or custom types, use a general encoder. If you need a sorted array of pairs with a final newline and have fixed field names, see [fastrows](fastrows.md).

## Build and use

Use regular GIL-enabled CPython 3.10+ with matching headers, a local C11 compiler and the main interpreter on macOS or Linux. This build was tested on an arm64 Mac. Choose a new or empty directory on a filesystem supporting hard links. The compiler is taken from `CC` or the local Python installation. On macOS the build looks up the SDK with `xcrun` when `SDKROOT` is unset.

```python
from speedups.fastobjects import build, load

binary = build("objects-build")
writer = load(binary)()
record = {"city": "Zürich", "ready": True}
reply = writer.encode(record)
assert reply == '{"city":"Zürich","ready":true}'.encode("utf-8")
record["ready"] = 1
record["city"] = record.pop("city")
assert writer.encode(record) == '{"ready":1,"city":"Zürich"}'.encode("utf-8")
assert writer.clear() is None
```

A separate build command is useful for an application that starts frequently. Reuse the resulting file for that interpreter and platform. Load only a binary you trust. The path is explicit, and importing the package never starts a build.

```sh
library=$(python3 -B -m speedups.fastobjects objects-library)
python3 -B - "$library" <<'PY'
import sys
from speedups.fastobjects import load
encode = load(sys.argv[1])().encode
sys.stdout.buffer.write(encode({"open": True, "remaining": 3}) + b"\n")
PY
```

## Contract and costs

- Pass one positional argument to `encode`. The record and all keys and values must be exact built-in types. Allowed values are `str`, `int` in [−2⁶³, 2⁶³−1], `True`, `False` and `None`. Empty keys and empty dictionaries work. The byte contract is compact `json.dumps` with `ensure_ascii=False`, `allow_nan=False`, comma and colon separators, followed by strict UTF-8 encoding.
- Wrong types or subclasses raise `TypeError`. Integers outside the range and strings with surrogate code points raise `ValueError` or a subclass. A failed call leaves the writer usable. Use one caller at a time. You can mutate the input between calls. Keep it unchanged during each call.
- The writer traverses every field. It stores no previous dictionaries or output. It starts with 2 KiB of local scratch storage, grows temporary storage as needed, copies the final bytes and frees temporary storage. Calling `clear()` is a no-op.
- CPython can cache a UTF-8 copy on a long non-ASCII string. The [independent checks](../benchmarks/objects/edges/README.md) describe an example where an 8,192-character input string kept 16,385 extra bytes. Dropping the writer cannot clear the caller's strings.

## Evidence

The [chosen source](../benchmarks/objects/CHOICE.md) ran on 22 previously unopened streams of changing dictionaries. A pass delivered 3,560 replies and 5,129,532 bytes. Times totaled 3.063 ms against 32.609 ms with Python's configured JSON encoder and 3.248 ms with direct orjson. All methods returned the same bytes. The [16-process repeat](../benchmarks/objects/repeat/RESULTS.md) found a 1.040× median ratio against orjson for freshly decoded objects, 0.994× for warmed objects and 1.005× with decoding included. The comparison covers one machine and CPython 3.13. Measure your own data, especially if a small startup or memory difference could matter.
