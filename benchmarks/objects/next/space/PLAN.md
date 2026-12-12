# Allocation and retention of compact UTF-8 objects

Compare five checked writers in fixed order, A, B, Reuse, Strings and Joint.
Use the same published build helper for each. Copy one source as
`A/objects.c` beside a private copy of `build.py`, build A, then load
only that binary in a fresh isolated CPython process. Run the following
synthetic cases in that process. Do not use application data or a clock.

## Inputs and verification

Each record has an integer revision and a sequence of distinct text fields.
The full matrix includes a tiny record, a medium record, 4,096 short fields,
short non-ASCII names or values, and four 65,536-character values in
several forms. The latter contrast plain ASCII with one newline at the
start, one at the end, frequent escapes, and non-ASCII text with and
without escapes. The early and late variants have equal output lengths.
Equal character counts need not imply equal byte counts. The quick option
reduces the number of fields and long string lengths for smoke tests.

Produce reference bytes from separate dictionaries with the standard
compact JSON encoder, Unicode output and strict UTF-8 encoding. Construct
fresh measured strings after the references. Never pre-encode the
measured records. Compare every reply including exact bytes type, order
and escaping. Fingerprint the reference bytes and record their lengths.

## Caller holds the record

Build the input, the small follow-up and measurement storage outside
tracing. Record the sum of shallow sizes of string keys and string values
separately. Collect garbage, start a fresh one-frame trace and construct
the writer. Encode the input once, repeat unchanged, update only the
revision integer and encode again, then send a one-field record. Reset
the peak before each call. At each return, sample current and peak bytes
while holding the reply. Verify the reply, drop it and sample live bytes
again. Sample immediately after clearing the writer and after releasing it.
Stop tracing and repeat the string size check while the input is still live.

Report the first peak and its excess above the live count with the first
reply held. The excess indicates transient traced space, including possible
temporary buffers. A retained buffer can increase live bytes without showing
up in the excess. Report live differences against the cleared writer after
the first reply is dropped and after shrinking. These differences can
include output caches and bookkeeping alongside reusable scratch. Report
the increase in shallow string sizes independently. Some CPython writers
cause the original string to keep its UTF-8 view until the caller drops it.

## Caller drops the record

Start a separate trace before creating either the writer or a fresh record.
Encode and verify it once, drop the reply and input, and sample the bytes
left live. Drop the writer directly without calling clear, sample again,
then collect and sample once more. This trace can reveal retained input
strings that were allocated before the first trace began.

## Limits

Disable automatic cyclic collection in each worker. Each case has one
trace of each kind. Report bytes and retain every checkpoint in JSON.
No thresholds or winner selection. CPython tracing can miss stack buffers,
native allocations outside the traced allocators and allocator slack.
A reallocation peak need not reflect simultaneous backing storage. Small
differences can come from interpreter bookkeeping. Traced and shallow-size
diagnostics overlap. Never add their totals. These observations cannot
establish RSS, timing, exact scratch capacity or absence of leaks.
