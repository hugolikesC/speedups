# Consume verified Git blobs one at a time

`Streaming` extends the [live batch reader](../../pipe/reader.py). It sends
a bounded group of object IDs to the same local Git process and delivers the
first verified reply as soon as it is complete. While Python analyses that
body, Git can work on the next request and fill the pipe. There are no
Python worker threads, extra Git processes or background queues.

With `labs/history/live` and `labs/history/live/next` on the import path,
use this pattern for a stream of requests.

```python
from stream.streaming import Streaming

with Streaming(repository) as src:
    for blob_ids in batches:
        answers = {}
        replies = src.iter_blobs(blob_ids)
        for oid in blob_ids:
            body = next(replies)
            answers[oid] = analyse(body)
            del body
        if next(replies, None) is not None:
            raise ValueError("extra blob")
        consume(answers)
```

The example assumes one result per distinct ID. The iterator itself
preserves order and duplicates. Keep the list of IDs if results must also
be emitted in that order. Commit and tree reads through `root_tree` and
`read_many` retain the original API. Calling `read_many` for blobs still
returns a list of bodies. Use `iter_blobs` for incremental delivery.

## Bounds and checks

* `iter_blobs(ids)` requires an open context. It takes a shallow tuple
  snapshot of the IDs and checks every ID against the base reader's
  lowercase 40-hex byte pattern before sending anything. The first
  `next()` starts work. An empty list sends no requests.
* Each group has the base reader's pipe-safe bound, at most 64 requests
  of 41 bytes each. Git receives no further group until the current one
  is drained. Only the ID references scale with the length of the list.
  The iterator reads one body at a time and does not retain the yielded
  body. Peak memory also depends on the largest individual object, pipe
  buffering, Git, and the caller. Use the explicit next call above. Python’s zip can retain its previous
  result tuple while fetching the next item, even after the loop body
  deletes its own reference.
* The original `_receive` verifies the expected ID and type, canonical size
  field, length, framing and recomputed Git SHA-1 before each yield.
  A later failure can occur after earlier verified bodies were delivered.
  Stage the derived results until every reply succeeds if the operation
  requires atomic publication.
* As in the base reader, `calls` counts launches and `requests` counts IDs
  sent, including duplicates and replies still outstanding after a failure.
  Both accumulate across contexts. Normal completion checks EOF and the
  Git exit status.

## Cancellation and limits

Use a single caller per reader and finish each iterator before starting
another read. Competing calls are rejected while replies are outstanding.
The last reply releases the pipe before being yielded, even if the caller
never requests the final `StopIteration`.

To stop early, close the iterator or leave the reader context. If there
are unread replies, the reader kills and waits for its Git child so a
blocked pipe cannot leave a process behind. Reopen the context to resume.
Closing exactly between groups leaves no pending reply and can keep the
reader open. An iterator from an old context cannot consume or cancel a
new context's work. Do not depend on garbage collection for cleanup.

This helper uses private functions from the adjacent reader and shares
its requirement for trusted local SHA-1 repositories. The amount of useful
overlap depends on the workload, Git buffering and the host. No performance
measurement is implied.

## Offline checks

Run `python3 -B check.py` here with Python 3.10+ and Git 2.29+. The tests
use synthetic pipe replies and a small temporary bare repository. They
check request boundaries, early delivery, release of references, stale
iterators, malformed replies, normal exit status, and cancellation. A
subprocess timeout covers a 4,098-request sequence with 2 MiB objects at
each end, plus abandoned large replies.
