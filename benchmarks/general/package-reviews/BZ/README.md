# Reusing a verified root for absolute links and parent steps

## Reproduction

Run from the directory containing `audit.py`. Set `REPO` to the repository root containing `speedups/pathindex.py`.

```sh
python3 -B audit.py "$REPO"
```

The script imports only the path index from the repository. A temporary synthetic document tree beside the script is removed on exit. The checks need a writable directory there. The experiment uses POSIX paths. It reports whether the filesystem permitted the optional symlink cases.

## Correctness

For every query the reference resolves the joined path with strict mode off, checks containment by components and then checks existence. The audit compares exact booleans or exception classes. It exercises both the public implementation and an experimental wrapper on a fresh index, in reverse with a warm index and after clearing the index. The tested filesystem allowed symlinks. Both methods agreed on 1,021 queries in each pass. Separate checks covered creation and removal followed by clearing.

The cases include all triples drawn from an empty component, a dot, a parent step and three ordinary names, from several bases. Other cases cover sibling prefixes, absolute links, literal punctuation, composed and decomposed accents, unusual names, invalid arguments and symlink behavior. Two examples rule out tempting shortcuts.

* The root is named `book`. Its sibling `booklet` contains `front`, and the root contains `let/front`. Removing the raw string prefix `book` from the sibling path would turn an outside result into an inside hit.
* The link `alias` points to `part/images`. Thus `alias/../index` can reach `part/index` even though `index` is absent at the root. Cancelling a name and a parent step before inspecting the name would lose that hit.

## Bottleneck and experiment

The public index walks ordinary relative links through previously observed directory entries. Absolute targets always take the full resolution path. A parent step above the root also triggers full resolution, even when the next component immediately returns to the root. Exported document sets can use several such spellings for the same assets.

The wrapper exploits the canonical root path already established by strict resolution. A single-leading-slash absolute path starts at the filesystem root. A dot-prefixed relative path from the canonical root starts at that root. While still on the verified ancestor chain, each parent step moves up one level, each exact next component moves down one level and empty or dot components leave the position unchanged. The common absolute prefix shortcut requires a trailing slash. This preserves the current directory by induction, provided the canonical chain stays accessible and unchanged.

At the first ordinary child below the root, the remaining components go to the existing directory walker. If the walk needs full resolution, the wrapper delegates with the original base and link. Unexpected sibling names, leading double slashes and other unsupported forms retain the public behavior. The wrapper leaves spelling, case and Unicode normalization to the filesystem and the reference implementation.

## Deterministic work counts

Each row starts with a fresh index. Each construction made one strict resolution and the usual directory check. The table excludes that common setup. Triples count calls to `Path.resolve`, `Path.exists` and `_Directory.observe` in order. Each observation attempts one metadata lookup. A resolution can do multiple operations internally.

| Batch | Queries | Hits | Public calls | Wrapper calls |
| --- | ---: | ---: | ---: | ---: |
| Relative targets | 48 | 32 | 0, 0, 56 | 0, 0, 56 |
| Absolute targets | 48 | 32 | 48, 48, 0 | 0, 0, 56 |
| Five different spellings per target | 240 | 160 | 240, 240, 0 | 0, 0, 56 |
| Outside sibling | 12 | 0 | 12, 0, 0 | 12, 0, 0 |
| Symlinked directory | 12 | 8 | 12, 12, 0 | 12, 12, 1 |

All base and link pairs in each batch are distinct. The 56 observations cover four sections, four image directories and 48 names including 16 misses. With more equivalent spellings, the wrapper can retain that observation count while each request still pays for string processing and traversal. A full scan of independent one-off names may gain little. The symlink batch adds an observation and still pays for every resolution.

These are Python call counts. They do not measure elapsed time or the underlying number of filesystem operations. The wrapper uses private walker details of the reviewed version. A production change could place the verified-prefix handling inside the POSIX branch and retain the original fallback. This requires a trusted stable tree, a stable root and a single caller. Clear cached observations after changes and recreate the index if the canonical root changes. This is an offline link check only.
