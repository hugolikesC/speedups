# Check line widths across local file versions

Compare successive saves of a file. For every version the tool prints
its byte length, row count, number of nonempty rows, number of rows
over a width limit and the widest rows with their one-based positions.
It checks the answers independently. Optionally compare whole-stream
times for two simple approaches and the combined package APIs.

Use Python 3.10 or later on macOS or Linux. Run from the repository
root. Supply the paths in the order you want to inspect.

~~~sh
python3 -B -m tools.streamlines --top 3 --width 96 before.py after.py
~~~

For a folder of saved versions, use filenames such as `001.txt`,
`002.txt` and `010.txt`. The tool sorts **filename bytes**, so an
unpadded `10.txt` precedes `2.txt`. It selects the files once. Quote the
glob so the shell leaves it for the tool.

~~~sh
python3 -B -m tools.streamlines --directory versions --pattern '*.txt'
python3 -B -m tools.streamlines --directory versions --pattern '*.txt' --repeat 3
python3 -B -m tools.streamlines --json --top 8 --width 100 v1.txt v2.txt v3.txt
~~~

The default is a single checked read with no timing. Defaults are
five winners and an 88-byte limit. A row exactly at the limit fits.
A result such as `2/105` means row 2 occupies 105 bytes. Longer rows
come first. Equal widths keep the earlier position first.

## What counts as a row

LF separates rows. An empty file has one empty row. A final LF adds a
trailing empty row. Only LF is removed. CR in CRLF counts as one byte,
as does a tab. UTF-8 characters may occupy several bytes. A row containing
spaces is nonempty. No decoding, syntax analysis or display-width
estimation takes place. Ask for more rows than exist to see them all.

The tool reads regular files only. It opens each path component relative
to a directory descriptor and refuses symbolic links, including links
in the parent path. Use the actual path to the directory. On systems
without the required POSIX support the reader stops. Directory selection
ignores subdirectories and includes hidden files matching the pattern.
A matching symbolic link or special file causes an error. Explicit file
lists can repeat paths. Choose stable versions that fit in memory.

The tool opens inputs read-only, runs no version control commands,
makes no network requests and writes results to standard output.
Normal output omits paths and file contents. Errors may name a path.
The input digest covers each version's eight-byte big-endian length
followed by its bytes, in order. Filenames and timestamps are excluded.
The reader checks for changes during individual reads. It does not
freeze a directory or guarantee a simultaneous view across files.

## How the package handles changes

[SnapshotReducer](../../docs/revisions.md) receives complete file bytes.
Its summary stores the widths and the two counts. At each join, the
last row on the left and the first on the right become one row. Adding
their widths and correcting the counts makes the result independent of
where a block boundary falls. No edit offsets are required.

[TopK](../../docs/ranking.md) gets replacements for changed positions.
It ranks row positions, so inserting one line can change many scores.
The table grows to the next power of two when needed. Unused positions
score −1 and always follow real rows, even empty ones. The tool limits
the reply to the current number of rows.

The scan counters describe callback work on the checked pass. They
exclude the cost of locating matches, editing the summary tree, copying
widths and finding score changes. TopK builds count new tables. The
replacement count excludes each table's initial scores.

## Compare the cost on your own files

Each `--repeat` adds three reads of the complete sequence, one for
each method. Three repeats balance the run positions. Six also cover
every ordering. The initial checked pass can warm the filesystem cache.

- **sort** splits each version and stably sorts IDs by width.
- **heap** uses the same scan and `heapq.nlargest`.
- **package** uses the reducer and checked ranking together.

The controls can reuse the previous answer for equal files or equal
widths. Each pass constructs fresh state, opens the files, reads and
fingerprints the bytes, computes and keeps every reply, then releases
the engine. Timing includes that whole pass. Directory enumeration,
the independent initial check, final comparisons and printing are
outside the clock. A changed input digest or mismatched answer stops
the comparison. JSON includes all elapsed times in nanoseconds and
the Python version. The text table divides each method's median by
the package median. Above one favors the package.

A small scan count can still mean a longer runtime. Width discovery
can touch every row. The reducer stores widths at several tree levels
and joining summaries can copy many entries. Ranking capacity follows
the largest row count seen. The independent check sorts every version.
Memory also includes the largest file and the retained answers for the
sequence. Compare on files representative of your own workload.

## Python use and checks

~~~python
from tools.streamlines import analyze, directory_files

paths = directory_files("versions", "*.txt")
report = analyze(paths, top=5, width=88)
print(report.versions[-1].widest)
~~~

`analyze` takes an iterable of paths. Use `[path]` for one file.
`top` must be positive. `width` and `repeat` must be nonnegative.
All three are plain integers. The result and individual answers are
immutable. File errors and invalid options raise exceptions.

~~~sh
python3 -B -m unittest tools.streamlines.test_streamlines
~~~

Tests use temporary synthetic files and simulated clock readings.
