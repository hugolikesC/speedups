# Updating a byte sequence after a splice

**Design and partial checker only.** No editor engine, application generator or performance data was completed in this study. The earlier [ordered aggregates experiment](../../labs/aggregates/README.md) covered point replacements at fixed length. This proposal allows insertion and deletion, so later bytes can change position.

A caller supplies an initial byte string and two deterministic functions. The first returns a small immutable summary of any byte string. The second combines the summaries of adjacent pieces, in their original order. They must obey

~~~python
scan(left + right) == merge(scan(left), scan(right))
~~~

The summary of an empty byte string is an identity on both sides. Combining summaries must be associative. Reversing them can change the result. For example, counting CRLF line endings requires detecting a carriage return at the end of the left piece followed by a line feed at the start of the right piece.

The proposed interface is `make(initial, scan, merge)`. Calling `value()` gives the whole summary. Calling `replace(start, stop, data)` returns the complete updated summary, equivalent to rescanning `doc[:start] + data + doc[stop:]`. Indices refer to the current byte string. The engine receives one edit at a time and earlier answers must stay valid.

The [draft audit](audit.py) exposes `verify(cases, special)` for an application generator and its own implementation of the proposed interface. It checks types, exact answers against rescans, arbitrary splits, interleaved edits and the stability of earlier replies. It assumes CPython reference counting for one lifetime check. Its original launcher required an unwritten workload module and is omitted. The checker has no bundled application and has not been validated end to end.
