# FirstStep on repeated byte blocks

[Results and limitations](RESULTS.md) · [Short account](SUMMARY.md) · [Audit](audit.py)

A compressed stream may tell you exactly how many times a block occurs. This experiment takes **ordinary, fully expanded bytes** with no hint about their structure. The engine looks for a repeat and verifies it during the first call. The [plan](PLAN.md) separates repeated, damaged, mixed and uniform inputs.

## What a skip proves

1. The [finder](repeat.rs) checks displacements in a shared interior window. Its three samples can reject a candidate quickly. Before accepting a run it compares whole slices at the proposed displacement and extends the comparison to both boundaries. Every claimed copy equals the first byte for byte. A candidate period is at most 1,024 bytes. The run must start within the first 8,192 bytes, contain at least 16 full copies and cover at least half the input rounded down. Scans shorter than 65,536 bytes avoid this search.
2. The [driver](stretch.rs) executes the real prefix, then some whole copies. It can meet a previous complete state at the same position in the input block. Because the restricted step has no hidden index or side effects, further copies follow the same path. Advance by a whole number of cycles and preserve the state.
3. Growing totals often prevent equality. Six observed states can suggest a polynomial of degree up to four per field. The [block proof](motif.rs) uses the [existing arithmetic verifier](../../first-process/native/hybrid/proof.rs) to execute all statements on each successive byte symbolically. A proposed state P at one block boundary must map identically to P at the next boundary throughout the remaining copies. Reject any shortened domain, possible failed arithmetic, unsupported branch or uncertain identity. A few matching observations alone never justify a skip.
4. The [main driver](lib.rs) executes the tail that remains. A failed attempt leaves the original state and data available to the [previous engine](../segments/README.md). It may try a different proof or evaluate the stream directly. Input checking still takes time proportional to the number of bytes read.

## Build and try it

Use a complete source checkout, Rust with the locked dependencies, a C compiler and a standard GIL-enabled CPython 3.10 or newer with development headers. The [recipe](build.py) runs the previous build with this directory as the crate root. Start here with fresh output directories.

~~~sh
python3 -IBS -bb build.py target local test
./local/tests
python3 -IBS -bb build.py --existing target local module
python3 -IBS -bb build.py --existing target local command
python3 -IBS -bb check.py local --command local/firststep
~~~

Try a running total whose state never repeats.

~~~python
import sys
sys.path.insert(0, "local")
import firststep

source = """def travel(data, seed):
    speed = seed
    distance = 0
    for change in data:
        speed += change
        distance += speed
    return distance
"""
data = bytes([1, 2]) * 500000
value, route, work = firststep.report(source, "travel", data, 0)
assert value == 750000500000
assert route == 61 and sum(work[:4]) == len(data)
print(value, route, work)
~~~

Route 60 denotes exact state equality and 61 a polynomial block proof. The five work counts for either are interpreted bytes, zero, skipped rule applications, native tail bytes and zero. The skipped bytes were still checked for equality. Other routes, trust assumptions and size bounds follow [the earlier interface](../segments/README.md). The standalone command accepts `firststep --report bytes program.py function data.bin seed`. The module does not import the supplied program. The verification scripts run trusted reference Python.
