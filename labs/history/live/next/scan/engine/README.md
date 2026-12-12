# Git line inventories with the joint LF and TAB counter

This is a lines-only adapter for the [chunks plan](../../limits/worker.py).
It extends [Chunked](../../chunks/chunks.py) and keeps its grouped local
Git protocol, object verification, iterator ownership and cancellation.
The shared library counts two byte values together on each read of
8,192 bytes or more. Smaller blobs and shorter reads, including tails,
use Python's built-in byte counts. The dispatch uses the actual read length.

## Running

Use Python 3.10+ with `ctypes`, local Git, a trusted SHA-1 repository
with all required objects available locally, and a trusted library
compiled for this process. Keep the relative layout under `labs/history`.
From this directory, build the library in a temporary location.

```sh
build="$(mktemp -d)"
case "$(uname -s)" in
    Darwin) export SDKROOT="$(xcrun --show-sdk-path)"
            shared=-dynamiclib
            lib="$build/scan.dylib" ;;
    Linux)  shared=-shared
            lib="$build/scan.so" ;;
    *)      echo 'Use a compatible local shared-library build' >&2
            exit 1 ;;
esac
cc -O3 -std=c11 -fPIC "$shared" ../scan.c -o "$lib"
```

Add `-DSCAN_PORTABLE` to disable explicit AArch64 NEON intrinsics.
Other targets use the standard C implementation by default. The compiler
may vectorize it. See the [scanner notes](../README.md) for the ABI.
The worker loads the supplied library once per stream, including on
small inputs. It never invokes a compiler or silently switches libraries.

Set `repo` to your local repository and supply one full lowercase
40-hex commit ID per input line in any order. The worker reads one ID,
writes and flushes the complete answer, then accepts the next ID.

```sh
python3 -I -B -S native.py --repo "$repo" --job lines --plan "$lib" --stats < revisions.txt
```

Each stdout line is compact JSON with rows `[path_hex,[bytes,lines,tabs]]`
ordered by raw path for regular `.py` files. With `--stats`, stderr gets
one `live-work` record per reply with the original chunks fields. Duplicates
within a snapshot use one answer per blob. Results and parsed trees transfer
from the immediately preceding snapshot. Each revision still reads its commit.

## Counting and verification

The reader hashes the canonical Git blob header and every payload byte
with incremental SHA-1. It requires the declared size, trailing separator
and matching object ID before returning counts. Each scan uses only the
newly filled prefix of one reusable 64 KiB buffer. That bound covers blob
scratch space only. Tree objects, path maps, result rows, output and Git
have separate storage. The reader owns the buffer exclusively, including
when `ctypes` releases the interpreter lock.

LF and TAB totals add over disjoint reads. A nonempty body ending in a
byte other than LF contributes one extra physical line exactly once.
Empty files have zero lines. All bytes, including NUL and CR, are read
without text decoding or translation. The Git separator stays outside
the hash and the counts.

Run `python3 -I -B -S check.py` to build both variants in temporary
storage and create a synthetic bare repository. The test checks packet
boundaries, short reads, corrupted objects and the dispatch threshold.
It compares full worker stdout against counts from the fixture bytes
and compares both output streams byte for byte against the chunks plan.
The requests cover repeated commits, identical trees, reversions, renames,
duplicate content, raw path bytes and empty snapshots. The test records
no timings. Library loading and the call overhead still matter for speed.
