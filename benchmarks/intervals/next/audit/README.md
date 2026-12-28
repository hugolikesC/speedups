# Replaying an interval failure

This supplemental [audit](PLAN.md) checks valid interval programs against a direct oracle. It does not load tournament records, measure speed or change the selection. The base class is read from ../../interval.py. An entrant supplies make(base, items, scan, join, identity, *, width=128, states=1) as described in the [tournament plan](../PLAN.md).

Use Python 3.10+ and the standard library from this directory. Only load trusted local code. The audit imports arbitrary implementation modules. It is not a sandbox.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S audit.py --all --out audit.json
~~~

The check uses temporary synthetic modules only. The all-code scan looks for ../A/candidate.py through ../CU/candidate.py. Use --held-directory DIR to choose another root or --base FILE to supply the original class explicitly. Use a fresh output path. Each scan reports counts and prints any first discrepancies. A completed scan can contain counterexamples.

To reproduce a recorded failure, replace A with an affected code. The original candidate, base and harness hashes must match.

~~~sh
python3 -I -B -S audit.py --replay audit.json --code A
python3 -I -B -S audit.py --replay audit.json --code A --replacement --source repaired.py
~~~

Replacement mode checks just the saved case against the specified trusted source. Passing one witness does not establish that a repair is complete. A single-source scan can exercise the full corpus again.

~~~sh
python3 -I -B -S audit.py --single repaired.py --out one.json
python3 -I -B -S audit.py --replay one.json --source repaired.py
~~~

The last command applies only when a single-source run found a discrepancy. Replay validates trace shape, checks the base, reruns the case and compares the exact failure. If the record claims one-operation minimality, replay also tries deleting each remaining command.

## File format

The outer JSON contains record and sha256. The digest covers the compact, sorted, ASCII-escaped JSON representation of record. Use a reader that preserves exact integers through 2⁶³−1. Digests detect changes. They do not establish provenance.

The record includes the format name, program pins, corpus digest, trace count and entries. The all-code mode has 99 assignment keys. Single mode has a single key named single. Each present source has a SHA-256 and a status. Missing sources and import errors have separate labels. Passed means that every trace agreed. Counterexample means a discrepancy reproduced in a freshly loaded module. Work limit indicates an inconclusive callback budget stop. Unstable means the reduced case failed to repeat exactly.

A witness stores the zero-based original case_number, reduced case, observed issue, original item and command counts, simplification_replays and one_operation_minimal. The issue identifies the zero-based command at, its op, the phase and failure kind. Construction has index −1. Short numeric outputs can appear as JSON arrays. Unexpected objects and exception messages are never serialized.

A case contains law, width, states, salt, lanes, items and ops. All lanes start with the same initial item tuple but have independent edits and distinct transition salts. Integer symbols 0–7 represent None, False, 0, True, 1, −1, −2 and 10²⁵ respectively. Symbols 8–11 are opaque items. The exact law and transition functions are in oracle.py. Operations are ordered JSON arrays.

~~~text
[lane, "query", start, stop]             # or append an incoming state
[lane, "repeat", position, count]        # or append an incoming state
[lane, "edit", [[position, symbol], ...]]
[lane, "clear"]
~~~

An omitted state defaults to zero. The lane chooses a live engine. Query bounds are half-open. Repetition keeps the position fixed. Edits are converted to immutable tuples and passed to replace. No operation uses an out-of-domain position or malformed payload.
