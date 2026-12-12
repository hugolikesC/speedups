# Deferred loading for Git line inventories

Use `lazy.py` in place of the [native worker](../engine/README.md) when
the volume of a session is unknown. Python 3.10+ and Git suffice for the
plain path. Supply a trusted shared library built for your interpreter
with the [scanner instructions](../README.md) to enable the optional
transition. The worker never builds or searches for a library.

Run from this directory with `repo` set to a trusted local SHA-1 Git
repository and one full lowercase 40-hex commit ID per input line.

```sh
python3 -I -B -S lazy.py --repo "$repo" --job lines --stats < revisions.txt
python3 -I -B -S lazy.py --repo "$repo" --job lines --plan "$lib" --stats < revisions.txt
```

Without `--plan`, all replies use the original [Chunked](../../chunks/chunks.py)
reader regardless of size. With a library path, the worker defers importing
`ctypes`, the scanner and the native worker until the first qualifying
blob brings the running sum to **at least 16 MiB** (16,777,216 bytes).

## What contributes

Only newly requested regular Python blobs of at least 8,192 bytes count.
A shared blob fetched once under two paths counts once. Reusing the previous
snapshot's result adds zero. A blob revisited after eviction contributes
again when actually requested. Small blobs never contribute, even when the
sum is only one byte below the threshold. Commits and trees are excluded.

Before activation, the worker reads the current bounded Git header.
It adds the size from a matching canonical blob header to the previous
verified total for the decision. This lets a single large file use the
library from its first body read. A small adapter returns that header to
the selected counter, which does its usual checks and reads directly from
the Git stream. No future ID or body is inspected. If a supplied path fails
to load at the crossing, the worker fails there. A run below the threshold
leaves the path unchecked. A valid large header can cause loading even if
its body later fails verification.

The reader borrows the pinned `Native._count` function at activation. Both
counter implementations expect a single `readline(128)` followed by body
and separator reads. They share the same reader's 64 KiB scratch buffer.
Every body still gets incremental SHA-1 verification. Once active, each
read of at least 8 KiB uses the joint LF and TAB scan. Smaller reads use
built-in byte counts. The switch lasts through the rest of the session.
The decision adds only a running total and temporary header state. The
ordinary tree and blob-result caches keep just the current generation
between requests.

Each reply is the full sorted compact JSON line from the chunks plan.
Optional `live-work` records on stderr have exactly the same fields.
Physical lines count LF plus one for a nonempty file lacking a final LF.
The fixed threshold is a heuristic. Header handling has a cost before
activation, and a session ending at the crossing can still pay library
startup for very little native work.

## Tests

Run `python3 -I -B -S check.py` with a C11 compiler on Linux or macOS.
The check imports the adjacent engine's test helpers for temporary builds,
the synthetic repository and the CLI control. Fresh isolated child processes
check deferred imports with the default and forced-portable libraries.
Cases include the one-byte gap, exact equality, repeated tiny and large
bodies, short reads, malformed packets, a missing library and unchanged
snapshots. The CLI checks compare both output streams byte for byte with
the original chunks plan. No timings are collected.
