# Searching build event logs

A build viewer searches a byte capture of interleaved worker events.
Each line records a stage, a unique job number, a target, an outcome
and a duration. The capture can end midway through its last line.

Each request has a 90% chance of copying a fragment around a job number,
with varying context up to 64 bytes total. Later job numbers and short
terms each have a 5% chance. Repeated zeros can overlap in timestamps.
Each window has a 25% chance of covering the whole capture. Otherwise,
two independent byte offsets define it, so a window can cut through a
match. The synthetic ASCII format omits binary payloads and multiline
diagnostics.
