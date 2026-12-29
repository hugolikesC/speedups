# Index a trusted vault in one command

`speedindex` reads a local folder or ZIP, writes the complete heading index to standard output and exits. The executable includes its scanner, ZIP reader and JSON writer. Once built, it needs no Python installation, package installation, server or cache of previous results.

## Build and check

Use a trusted local Go toolchain on Apple silicon. The example uses Go 1.27.5 and targets arm64 macOS. The resulting binary here declares a macOS 13.0 minimum. Run from the directory containing [speedindex.go](speedindex.go) and [speedindex_test.go](speedindex_test.go). Both use only the standard library.

```sh
export GOTOOLCHAIN=local GOPROXY=off CGO_ENABLED=0 GOOS=darwin GOARCH=arm64
export GOMAXPROCS=1 GOWORK=off GOENV=off
out=$(mktemp -d)
go build -trimpath -buildvcs=false -ldflags='-s -w -buildid=' \
  -o "$out/speedindex" speedindex.go
go test speedindex.go speedindex_test.go
shasum -a 256 "$out/speedindex"
```

The SHA-256 of the local build was `36899f1ef72e61eb72c503f7663dfda47394c57e8621c7446857c53ecdd9e8e5`. A different toolchain can produce different bytes. The tests cover fence widths, whitespace, JSON escaping, Unicode, file order, empty results, links, malformed files, damaged archives, duplicate names and limits.

## Run

Set `VAULT` to the folder containing `Start Here.md` and `ZIP` to the archive containing `Speedups Galaxy/`. Each command runs independently. Keep `GOMAXPROCS=1` in the environment to limit simultaneous Go execution to one processor.

```sh
"$out/speedindex" Home "$VAULT"
"$out/speedindex" Folder "$VAULT"
"$out/speedindex" Zip "$ZIP"
```

`Home` reads only `Start Here.md`. `Folder` recursively selects regular files ending in lowercase `.md`. `Zip` selects the same suffix beneath the exact `Speedups Galaxy/` prefix and opens the selected members without extracting files. The full modes sort by slash-relative name. The result is a UTF-8 JSON array of `[path, headings]` rows with a final LF. Each heading is `[level, title]`. Empty pages retain their rows. An empty selection yields `[]`.

## How it works

The command validates each page as UTF-8. ASCII markers can then be found directly in the bytes. Only LF ends a line. Up to three spaces may precede one to six hashes, followed by a space, tab or line end. The scanner trims horizontal spaces and tabs and removes a final run of hashes when separate from the title. A run of at least three backticks or tildes opens a fence. A close needs the same character, at least the opening width and only spaces or tabs afterward. Each page starts outside a fence. See the [reference grammar](../headings/reference.py).

The same pass over lines appends heading pairs to the output buffer. The writer escapes quotes, backslashes and ASCII control characters and keeps other UTF-8 bytes, including U+2028 and U+2029. It reuses a page buffer and retains the complete output until validation succeeds. Input errors produce a diagnostic on standard error and a nonzero exit status.

On the original trusted Galaxy copy the output matched [index.py](../vault-launch/index.py) using the reference scanner byte for byte. Each full mode returned 500 pages in 103,220 bytes. `Home` returned 78 bytes. These are correctness checks. Building, obtaining and launching the executable have separate costs.

## Input assumptions and limits

Use a trusted, unchanged, local POSIX tree or archive. Relative names must already be UTF-8 in NFC. The Python command normalizes names. This implementation assumes NFC and sorts UTF-8 bytes, which preserve Unicode code point order. It neither checks nor repairs normalization. ZIP names containing non-ASCII characters must carry the UTF-8 flag.

The command rejects symbolic links and irregular files in the selected tree, and requires single-link regular files. ZIP checks cover central directory names and declared file types, including duplicate names, absolute paths, traversal, backslashes, colons, NUL and file-as-directory conflicts. The command reads selected Markdown bodies only. It assumes trusted parent directories and stable files throughout. It provides no sandbox for hostile archives or concurrent filesystem changes.

The limits are 16,384 entries, 64 path components, 4,096 bytes per name, a 32 MiB ZIP, 4 MiB per page, 64 MiB of selected Markdown and 32 MiB of JSON including the final LF. ZIP path limits include the prefix. The ZIP library reads the central directory before the entry-count check. The JSON limit is checked after each page. Memory also includes names, archive metadata, working buffers and the Go runtime.
