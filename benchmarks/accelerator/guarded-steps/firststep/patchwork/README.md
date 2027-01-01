# FirstStep on several repeating regions

[Install FirstStep 0.3.0](USAGE.md) · [Results](RESULTS.md) · [Short account](SUMMARY.md) · [Mac tables](TABLES.md) · [Debian tables](linux/TABLES.md)

The [one-region engine](../motifs/README.md) could lose its advantage when one byte changed near the middle of a repeated stream. This version searches for fresh evidence after each break. It takes fully expanded bytes and receives no regions or repeat lengths from the caller.

## How the scan works

- [Find regions](pieces.rs). Check a few displaced bytes, then compare exact slices. Determine how far each candidate actually extends and choose whole copies on both sides of an overlap. Retain at most 32 ordered, nonoverlapping regions with periods up to 1,024 bytes. Each retained region needs at least 8,192 bytes and twelve whole copies. Together they must cover at least half the input. Fast rejection and local boundary choices may miss useful runs.
- [Advance the state](stitch.rs). Process the actual gap from the previous position. Observe the state at whole-copy boundaries. If an earlier state recurs, consume only complete cycles. Otherwise use three observations to suggest a quadratic change, or six to fit a higher degree. Only the latest observation has to be real in the proposed history. The [block verifier](../motifs/motif.rs) checks the complete rule, every byte and the full proposed domain from that actual starting state. A guess alone never authorizes a jump.
- [Finish exactly](lib.rs). Start each new region at the actual output state of the last advance. Include incomplete copies in the next gap. Stop at the first failed proof or excessive gap. If there was no advance, resume the previous general engine with the original input. After any success the remaining bytes start from the last verified state. The tail is interpreted when short and compiled otherwise.

## Reproduce

Use a complete checkout, a C compiler, Rust with the locked dependencies and GIL-enabled CPython 3.10 or newer with development headers. Start in this folder with fresh output paths.

~~~sh
python3 -IBS -bb build.py target local test
./local/tests
python3 -IBS -bb build.py --existing target local module
python3 -IBS -bb build.py --existing target local command
python3 -IBS -bb check.py local --command local/firststep
~~~

A laboratory example uses two constant sensor readings with a single unusual reading between them. The code sees neither the boundary nor the number of copies.

~~~python
import sys
sys.path.insert(0, "local")
import firststep

source = """def reading(data, seed):
    level = seed
    area = 0
    for change in data:
        level += change
        area += level
    return level, area
"""
data = bytes([1])*400000 + bytes([7]) + bytes([2])*599999
value, route, work = firststep.report(source, "reading", data, 0)
left = 400000 * 400001 // 2
right = 599999 * 400007 + 599999 * 600000
assert value == (1600005, left + 400007 + right)
assert route == 63 and work[-1] == 2 and sum(work[:4]) == len(data)
print(value, route, work)
~~~

Route 62 means one proven advance and 63 means several. The five counts are interpreted bytes, zero, skipped rule updates, native tail bytes and the number of successful advances. The first four sum to the input length. A verified repeated byte is read even when its update can be omitted. The same supported languages, input limits and trust assumptions as [FirstStep 0.2.0](../segments/USAGE.md) apply. The [plan](PLAN.md) defines the independent data comparison.
