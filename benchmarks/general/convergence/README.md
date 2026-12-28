# Exact final states from finite event histories

A transition table answers one question. Given the current state and an event code, which state comes next? A suffix may lead to the same final state from **every** incoming state. In that case the earlier history cannot affect the answer. This experiment tests a bounded search for that property against five controls, including two compiled loops. The [plan](PLAN.md) defines the data, author interface and costing rules.

## Try the algorithm

Use GIL CPython 3.10 or newer on macOS or Linux with a C11 compiler and Python headers. No installation or external packages are required. The helper builds a temporary local module. Use only trusted sources.

~~~python
from native import compiled

# An arrival increases the inventory by one, a sale decreases it.
# Values saturate at zero and three. Neither event alone is a reset.
table = (bytes([1, 2, 3, 3]), bytes([0, 0, 1, 2]))
histories = ((2, b"\1" * 200 + b"\0" * 4), (1, b""))
with compiled() as c:
    ticket = c.validate(table, histories)
    assert c.direct(ticket) == c.reset(ticket) == c.converge(ticket) == (3, 1)
    states, counters = c.account(ticket, 2)
~~~

Validation rejects non-exact types, irregular or out-of-range transitions, invalid initial states and event bytes, and excessive lengths. The limits are 256 event codes, 256 states, 128 histories, 65,536 events per history and 262,144 per batch. Empty histories and batches are valid. Only the opaque token returned by validate is accepted by the native solvers. A token keeps the original tuples alive. It can be reused safely because every component is immutable. There is no unchecked raw pointer API.

## Why it works

For a transition T and the known suffix function F, prepending that event yields the map s ↦ F(T(s)). A constant map proves the final answer without any earlier input. The Python bytes control computes this composition directly. A constant transition row alone also suffices, followed by ordinary evaluation of the remaining events. Reset detects every such row independently of its event number. With one reset code, XOR against eight copies of the code permits testing a full word for a zero byte. Loads use memcpy inside the input bounds. The scalar backward loop finds the exact last occurrence.

Converge searches suffixes starting with eight events and expanding by up to fourfold. It propagates states zero and S−1. Different answers prove that this suffix cannot force the result. Agreement alone is insufficient. For example, the transition (0, 1, 0) keeps the middle state even though its endpoints agree.

1. If all participating rows are nondecreasing or nonincreasing, their composition is monotone in one direction. It takes every intermediate state to a value between the two endpoint results. Equality proves constancy. The implementation checks all adjacent pairs when it first needs the ordering of a row, then remembers only that property for the current batch.
2. Otherwise a bounded backward composition checks all S states explicitly. It alternates between two scratch arrays. Finding a constant map at any step suffices. When the search fails or exhausts its budget, the original starting state and exact reset-aware forward loop determine the answer.

A history shorter than 32 events goes straight to the reset-aware method. An available reset in the final 32 events also allows a direct jump. If every map preserves the two extreme states as a set, no suffix can coalesce those endpoints. That case goes straight to a full scan. Otherwise the window limit is the smaller of 1,024 and a quarter of the history length. An extra window can test the largest affordable all-state map before widening. Full-map work is charged against two cells per original event. After two failed long searches, the next six long histories use the reset-aware loop. A pause may miss a saving but cannot change the answer.

For A event codes, S states, H histories and N events, batch time is O(AS + H + N). Monotonicity checks cost at most AS adjacent inspections. Endpoint windows grow geometrically apart from budget and final cutoffs. Each history spends at most 2n full-map cells, and reset and fallback loops are linear. The C core uses bounded temporary storage for row pointers, flags and two 256-byte maps, plus the output tuple. All loops run under the GIL. Only the final state is observed. Intermediate outputs, side effects, unbounded counters or transitions changing with time require a different model.

## Reproduce the study

Run from this directory. The first two commands use synthetic fixtures only. For a new study use a fresh copy without existing JSON records. By default each author supplies CODE/workload.py under this directory. Append --held-directory DIR to the enrollment, recording, replay and tables commands for an alternate parent of the code folders. Use the same source contents throughout.

~~~sh
python3 -I -B -S -bb -X dev check.py
python3 -I -B -S -bb test_trial.py
python3 -I -B -S trial.py --freeze
PYTHONHASHSEED=280173 python3.13 -B -S trial.py --check
PYTHONHASHSEED=280173 python3.13 -B -S trial.py --measure --out py313.json
PYTHONHASHSEED=280173 python3.15 -B -S trial.py --measure --out py315.json
PYTHONHASHSEED=280173 python3.13 -B -S trial.py --verify py313.json py315.json
PYTHONHASHSEED=280173 python3.13 -B -S trial.py --replay py313.json py315.json
PYTHONHASHSEED=280173 python3.13 -B -S tables.py > RESULTS.md
~~~

Freeze hashes sources without importing applications and writes sources.json. Check executes trusted local application code and creates eligibility.json. Both require new paths. An existing release can go straight to verification. Verification rebuilds the native module and checks source and input identity, ordered outputs against the reference, native work, schedules and timing structure. Replay also regenerates eligibility and checks each ordinary implementation under both cost boundaries without clocks. A digest verifies consistency and cannot prove that a measured duration was observed.
