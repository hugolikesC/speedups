# Select records by byte offset

Retrieve the last few lines or a batch of record ranges from a regular
uncompressed file. The Python implementation needs no third-party
packages. An optional C library accelerates counting and locating single
bytes. The file can contain arbitrary binary data.

## Start here

Use Python 3.9 or newer on a POSIX system with `os.pread`. The examples
below create a tiny local file. The slice command writes the fourth,
first and second records in that order.

```sh
printf 'first\nsecond\n\nlast\n' > example.bin
python3 scan.py example.bin --tail 2
python3 scan.py example.bin --slice -1 end --slice 0 2
python3 scan.py example.bin --delimiter-hex 0a0a --indexed --tail 1
python3 check.py --python-only
python3 bench.py --python-only --quick
```

For a single tail, read backwards only as far as needed. For a batch
requested once, use `read_ranges`. It scans positive endpoints from the
front and negative endpoints from the end, stopping when the requested
ranks are known. For repeated batches, keep an `Index` open. Each file
page gets one cumulative count of delimiters. Locating a boundary uses
binary search followed by a search inside just that page.

```python
from scan import Index, read_ranges, tail

path = "example.bin"
assert tail(path, 2) == b"\nlast\n"
assert read_ranges(path, [(1, 2), (-1, None)]) == [b"second\n", b"last\n"]

with Index(path) as ix:
    assert len(ix) == 4
    assert ix[-2] == b"\n"
    assert ix[0:2] == b"first\nsecond\n"
    assert ix.bounds([(0, 1), (-1, None)]) == [(0, 6), (14, 19)]
    assert ix.read([(0, 1), (2, 4)]) == [b"first\n", b"\nlast\n"]
    with open("selected.bin", "wb") as out:
        ix.copy((1, 3), out)
```

`Index.bounds` gives half-open byte spans without loading their contents.
Use `Index.copy` or the command-line `--indexed` option for bounded-buffer
output. Both can leave partial output if the destination fails. Keep
the destination separate from the input. `read`, `read_ranges` and
`tail` materialize their outputs. Overlapping or repeated selections
are returned in caller order and can duplicate bytes.

### Exact record rules

- A delimiter is any nonempty `bytes` sequence. The default is one byte
  of value 10. No encoding, newline conversion or quote processing occurs.
- Match from left to right without overlap. Every match ends a record,
  including the delimiter bytes in that record. Consecutive delimiters
  preserve empty payloads. A final delimiter creates no additional record.
- An empty file has zero records. Any nonempty remainder becomes one last
  record. For example, `b"aaaaa"` with delimiter `b"aa"` gives
  `[b"aa", b"aa", b"a"]`.
- Record slices use zero-based, half-open Python indexing. Negative
  endpoints count from the end and out-of-range endpoints are clipped.
  Use a pair `(start, stop)` or a contiguous `slice`. A backwards range
  is empty. Non-unit steps are rejected. Individual out-of-range integer
  indices raise `IndexError`.
- Use an unchanged regular file. An index holds its original descriptor
  and checks device, inode, size and modification and change times.
  Detected changes raise `FileChanged`. These checks cannot provide a
  transaction across concurrent writes. The index is in memory and lives
  for the lifetime of the object.

### Space and boundary handling

A one-byte index for \(N\) bytes at page width \(P\) stores
\(8\lceil N/P\rceil\) bytes of packed counts. With 4,096-byte pages
that is 2 MiB per GiB plus small object overhead. Construction reads
the file in bounded chunks of about 1 MiB. Query planning uses space
proportional to the number of requested endpoints and one page of data.
Repeated offsets in the same batch share the search. The total output
size is separate from index size.

For a delimiter of length \(D>1\), the effective page is at least
\(D\) bytes wide. Each page sees up to \(D-1\) extra bytes on its right,
so it can count every match beginning within the page. Only one match
can cross the boundary. If such a match exists, its exact ending comes
from the first prefix that reaches the page's final count. The next
page skips those consumed bytes. This extra skip value costs one more
packed integer per page. A naive search from the right would give
different cuts for some overlapping delimiters. The multi-byte versions
of `tail` and `read_ranges` therefore build a temporary forward index.

### Optional native code

A C11 compiler enables the native tests and timings.

```sh
python3 check.py
python3 bench.py --quick
python3 bench.py --json > local-results.json
python3 bench.py --report local-results.json
```

To reuse the compiled library within one program, build once and pass
the same kernel to the selection functions. For deployment, pass a
trusted prebuilt library path to `Native` or `--library`. The compiler
uses standard `CC`, `CPPFLAGS`, `CFLAGS` and `LDFLAGS` overrides.

```python
from tempfile import TemporaryDirectory
from scan import Index, Native, build, tail

with TemporaryDirectory() as tmp:
    kernel = Native(build(tmp))
    with Index("example.bin", kernel=kernel) as ix:
        assert ix[-2:] == tail("example.bin", 2, kernel=kernel)
```

The native code uses NEON on supported arm64 builds, SSE2 when enabled,
and a scalar fallback elsewhere. Each vector lane can hold 255 matches
before reduction, so the accumulator resets at most every 255 vectors.
Full-width loads are restricted to complete vectors. Multi-byte
delimiters use Python in all modes.

## Validation and benchmarks

`check.py` compares results with an independent `bytes.split` oracle.
It covers 2,040 short word and delimiter pairs, random binary files,
cross-page matches, self-overlapping tokens, short writes, very long
records, stale files and the CLI. Native runs separately test the host
kernel and an explicitly scalar build around vector and accumulator
boundaries.

[benchmark.json](benchmark.json) records a run on an arm64 Mac with NEON.
The 8 MiB synthetic file had 87,487 binary records and an unterminated
last record. Twelve batches each requested eight random ranges up to
eight records long. Each method ran in its own process on a warm file
cache. Times are medians of seven trials. Each trial times one complete
batch workload and averages 16 short tails and three wide tails. Wide
tails return 16,384 records here. Every output is hashed outside the
timed interval and checked against a whole-file split.

`split` retains all payloads. `mmap` advances sorted search cursors.
`reverse` reads 64 KiB chunks backwards and uses `rsplit` for the
boundary. `direct` is the one-shot API. `sparse` stores packed counts
per page. `dense` stores every record offset in a packed array.
The `-C` methods reuse the same loaded native library. The dense native
baseline uses a count pass to size each block followed by `memchr`
to materialize its positions.

Build times cover file preprocessing. The batch and tail columns
exclude that preprocessing, so they show reuse cost for indexed methods.
For direct methods they include opening the file. Build plus batches
is a median of per-trial sums. Peak RSS covers each worker, including
Python. A separate pass uses `tracemalloc` to estimate peak Python
allocations, including outputs and temporary buffers. Index bytes count
just the logical packed entries.

Method | Build ms | Batches ms | Build + batches ms | Tail 128 µs | Wide tail ms | Index bytes | Python peak MiB | RSS MiB
---|---:|---:|---:|---:|---:|---:|---:|---:
split | 6.332 | 0.064 | 6.388 | 1.672 | 0.299 | payload | 19.35 | 48.77
mmap | 0.000 | 84.712 | 84.712 | 51.575 | 2.001 | 0 | 1.50 | 35.44
reverse | 0.000 | — | — | 39.130 | 0.695 | 0 | 3.13 | 29.12
direct | 0.000 | 58.519 | 58.519 | 44.570 | 1.152 | 0 | 4.00 | 31.00
sparse | 3.299 | 0.446 | 3.748 | 5.188 | 0.052 | 16,384 | 2.02 | 27.61
dense | 6.586 | 0.115 | 6.764 | 2.865 | 0.077 | 699,904 | 2.19 | 36.05
direct-C | 0.000 | 6.900 | 6.900 | 25.266 | 0.191 | 0 | 4.00 | 29.80
sparse-C | 0.942 | 0.604 | 1.800 | 5.560 | 0.112 | 16,384 | 2.02 | 27.77
dense-C | 2.147 | 0.096 | 2.241 | 2.575 | 0.051 | 699,904 | 2.62 | 29.48

For this workload, sparse native preprocessing plus 12 batches took
1.800 ms versus 2.241 ms for the dense native baseline. The packed
page counts used 16,384 bytes versus 699,904 bytes of dense offsets.
The sparse native combined time ranged from 1.006 to 5.186 ms on this
shared machine. The 0.096 ms dense lookup was faster than the 0.604 ms
sparse lookup once both indexes existed.

A [second run](benchmark-reuse.json) with a terminated final record
and 96 batches illustrates the tradeoff. Dense native build plus queries
took 3.072 ms, ahead of sparse native at 4.517 ms. To reproduce that run,
use `python3 bench.py --groups 96 --repeat 3 --terminated --json`.

For single tails, compare the rows with no preprocessing. Direct native
took 25.266 µs and 0.191 ms for the short and wide cases, while the
reverse-chunk baseline took 39.130 µs and 0.695 ms. Pure Python direct
was slower than that baseline on both. Recording a native win assumes
a reused library. Compiling and initially loading it took a further
3.496 s and 0.267 s on the first run, or 0.143 s and 0.216 s on the
second. Interpreter startup, library setup, fixture generation, output
hash checks and teardown are outside the file-operation timings. These runs
do not measure cold storage, compression, CSV quoting or multi-byte
delimiter performance. Benchmark the intended file shape and reuse level.
