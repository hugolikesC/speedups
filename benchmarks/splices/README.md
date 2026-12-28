# Updating a byte sequence after a splice

Five editors and three controls use one [measurement plan](PLAN.md). The [driver](trial.py) records the [source fingerprints](sources.json) and checks every reply. The earlier [ordered aggregates experiment](../../labs/aggregates/README.md) covered point replacements at fixed length. This proposal allows insertion and deletion, so later bytes can change position.

A caller supplies an initial byte string and two deterministic functions. The first returns a small immutable summary of any byte string. The second combines the summaries of adjacent pieces, in their original order. They must obey

~~~python
scan(left + right) == merge(scan(left), scan(right))
~~~

The summary of an empty byte string is an identity on both sides. Combining summaries must be associative. Reversing them can change the result. For example, counting CRLF line endings requires detecting a carriage return at the end of the left piece followed by a line feed at the start of the right piece.

The proposed interface is `make(initial, scan, merge)`. Calling `value()` gives the whole summary. Calling `replace(start, stop, data)` returns the complete updated summary, equivalent to rescanning `doc[:start] + data + doc[stop:]`. Indices refer to the current byte string. The engine receives one edit at a time and earlier answers must stay valid.

The [draft audit](audit.py) exposes `verify(cases, special)` for an application generator and its own implementation of the proposed interface. It checks types, exact answers against rescans, arbitrary splits, interleaved edits and the stability of earlier replies. It assumes CPython reference counting for one lifetime check. Synthetic applications are opened only after development selection. The [independent audit](G/README.md) tests general editors even when summaries are opaque.

## General editors

* [A](A/README.md) keeps a balanced tree of bytes with cached summaries.
* [B](B/README.md) reuses prefix and suffix answers over blocks.
* [D](D/README.md) centers a window between two stacks of trees.
* [E](E/README.md) reduces summaries within an eight-way tree.
* [H](H/README.md) keeps a local edit window and delays work on inserted pieces.

## Reproduce the decision

The [controls](controls.py), [six development profiles](development.py), [validator](F/README.md) and [work counts](C/README.md) use only Python 3.10+. Run these commands from this directory on a fresh checkout. The development measurements used CPython 3.13 and 3.15. Use 3.13 for the decision. Choose unused paths for new records.

~~~sh
python3 -I -B -S -bb trial.py --audit
python3 -I -B -S -bb trial.py --check development
PYTHONHASHSEED=280173 python3 -B trial.py --measure development --out local.json
python3 -B trial.py --choose local.json --out my-choice.json
python3 -B trial.py --replay local.json
~~~

The first timing in each recorded pair is the complete run in nanoseconds. The second covers construction through the first answer. The record includes the warmup order but omits its times. Verification checks the streams, complete reference digests and schedule. Replay also executes all contenders and compares their work counts. These checks cannot reconstruct elapsed times.
