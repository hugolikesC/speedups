# Speedfind 1.1.0

Give Speedfind a list of terms and one or more local files. It prints one row per file, in argument order, containing the numbers of the terms found anywhere in that file. One invocation prepares the search and writes JSON. There is no index to build beforehand or remove afterwards.

[Download the kit](https://github.com/hugolikesC/speedups/releases/tag/speedfind-v1.1.0) · [Measurements and slow cases](https://github.com/hugolikesC/speedups/blob/speedfind-v1.1.0/benchmarks/accelerator/first-search/command/stream/RESULTS.md) · [Source](https://github.com/hugolikesC/speedups/tree/speedfind-v1.1.0/benchmarks/accelerator/first-search/command/stream)

## Try it

Download the archive and `SHA256SUMS` to the same empty directory. The included executable targets Apple Silicon Macs running macOS 13 or newer. It has a local ad hoc signature and no Apple notarization. If you prefer to build locally, use the source instructions below. No administrator access or installation is required.

~~~sh
shasum -a 256 -c SHA256SUMS
tar -xzf speedfind-1.1.0-macos-arm64.tar.gz
cd speedfind-1.1.0-macos-arm64
shasum -a 256 -c CHECKSUMS.txt
./speedfind examples/terms.txt examples/day.txt examples/night.txt
~~~

The terms are `orange`, `pear`, `plum` and `orange` again. The first file contains “pears and oranges” and the second contains “one plum”. A repeated query keeps both of its line numbers. A word occurring several times counts only once per query.

~~~json
[[1,2,4],[3]]
~~~

For file names and terms, use this form.

~~~sh
./speedfind --labels examples/terms.txt examples/day.txt examples/night.txt
~~~

~~~json
[{"file":"examples/day.txt","terms":["orange","pear","orange"]},{"file":"examples/night.txt","terms":["plum"]}]
~~~

## Use your files

~~~sh
./speedfind [--labels] [--] TERMS FILE [FILE ...]
~~~

- Use a stable set of trusted regular files. A repeated path produces a repeated row. There is no directory traversal. Quote names that contain spaces and use `--` before a terms file whose name begins with a dash.
- Supply one nonempty literal per line using LF or CRLF. The last line can end at the end of the file. Spaces and case matter. Matching uses exact bytes, including inside words. There is no normalization, pattern syntax or word boundary rule. No matches give an empty list.
- Supply 1 to 4,096 terms of 1 to 1,024 bytes each. The terms together can use 256 KiB, with a separate file limit of 264 KiB including line endings. Supply 1 to 16,384 documents of up to 16 MiB each and 128 MiB combined. Your operating system may impose a smaller command line limit.
- With `--labels`, paths and terms must be valid UTF-8. The size check adds all path lengths and the length of each matching term plus eight bytes per hit. Its limit is 32 MiB before JSON escaping. For dense results use numbered output and redirect it to a file.
- Speedfind holds the inputs and one bit per possible match, rounded up to whole 64-bit words per row. It validates results before printing and writes the JSON in chunks. Check for a successful exit before using the output. A failed write can leave a partial file.

## Build from the kit

Use Go 1.23 or newer. The measured build used Go 1.27.5 for darwin/arm64. All Go sources and tests are in `source` with their module file. There are no third-party modules.

~~~sh
cd source
export CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off
go test -count=1 .
go vet .
go build -trimpath -buildvcs=false -ldflags="-s -w -buildid=" -o ../rebuilt .
cd ..
./rebuilt examples/terms.txt examples/day.txt examples/night.txt | diff - examples/numbers.txt
./rebuilt --labels examples/terms.txt examples/day.txt examples/night.txt | diff - examples/labels.txt
~~~

For the measured build, the SHA-256 of the executable is `be8e871dcf8fc6dc82c7eec8d8bec472b25807a56d632893cd1acffaeab86ef8`. A different Go version, platform or module path can change the bytes. In a repository checkout, copy the nine Go files and `../go.mod` in a new, otherwise empty directory before running the build commands there.

## When it helped

The biggest saving came when almost every term appeared. A deliberately dense test printed 8,388,608 numbers and reduced peak memory from about 269 MiB to 6.4 MiB. A no-match run on the same scale took about as long as before. Across 100 searches of project files the time difference from 1.0 was below 2% in each pass. Benchmark a representative request, including output, before switching tools.
