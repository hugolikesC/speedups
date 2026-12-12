# Verified counts without buffering a large Git blob

`Chunked` extends [Streaming](../stream/streaming.py) with a specialized
operation for byte, line and tab counts. It still supports full blob
reads, commit lookup and tree batches. It uses the same local SHA-1 Git
process, with no extra threads or jobs.

With `labs/history/live` and `labs/history/live/next` on the import path,
pass the lowercase 40-hex IDs as ASCII bytes.

```python
from chunks.chunks import Chunked

with Chunked(repository) as src:
    for oid, answer in zip(ids, src.iter_counts(ids), strict=True):
        byte_count, lines, tabs = answer
        consume(oid, byte_count, lines, tabs)
```

Every reply is a fresh three-integer list. Inputs and outputs stay in
order, including duplicates. Each LF ends one physical line. A nonempty
file without a final LF has one more line. An empty file has zero lines.
Tabs are literal byte 9. No source decoding or execution is involved.

## Reading and validation

The reader checks the ID list and snapshots its references before sending
any requests. It issues one bounded request group at a time using the
[base reader's](../../pipe/reader.py) pipe limit. Each response must have
the requested ID, type `blob`, a canonical decimal size no greater than
`sys.maxsize`, exactly that many bytes and one LF separator. The reader
recomputes SHA-1 over the Git object header and all body bytes. It emits
the counts only after both framing and digest checks pass.

For a body below 8 KiB a single bounded read allows direct counting on
bytes. For larger bodies the reader lazily allocates one 64 KiB bytearray
and reuses it across requests. Each `readinto` target is capped at the
remaining body length. Positive short reads advance by the actual byte
count. Only the filled prefix contributes to the digest and the counts.
The final-line correction uses the last filled byte of the final chunk,
even when a short read has left stale bytes behind it. No per-block line
correction is needed.

Python body storage for this operation is bounded independently of blob
size. A retained buffer and a later small read can coexist. The ID
snapshot, path and tree maps, caller-held results, Git's own memory,
kernel pipes and the reader's standard I/O buffers are separate costs.
`iter_blobs` still yields complete bodies for analyses that need them.
The two thresholds are implementation choices, without a speed guarantee.

## Lifetime and checks

Use one caller per reader. Do not mix pending replies with other reads.
A bad reply aborts the process. Close the iterator or leave the context
if stopping early. Unread replies trigger cancellation and reaping.
Reopen the context to resume. A drained group can release the pipe before
the caller asks for the next value. A stale iterator cannot consume or
cancel work on a replacement process. As in the base reader, `calls`
counts Git launches and `requests` counts IDs sent, including any sent
but unread. These counters accumulate across contexts.

Run `python3 -B check.py` here with Python 3.10+ and Git 2.29+. Synthetic
replies test both boundaries, forced short reads, reuse of a single
buffer, digest changes invisible to the counters, malformed frames,
stale iterators and mixed operations. A second check streams over 2,000
requests through a temporary bare Git repository, including repeated
large blobs and an early close. The subprocess timeout guards against a
blocked pipe.
