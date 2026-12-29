# Check both one-shot commands

Run from this directory with a trusted local build of `speedindex` and the matching `lean.py` source. Keep [the original line oracle](../headings/oracle.py) in the sibling study. No vault path, network access or installed extension is needed.

```sh
python3 -IBS qualify.py /path/to/speedindex /path/to/lean.py
```

The checker creates six temporary vaults and matching ZIP archives. The empty selection exercises Folder and Zip. The other five also exercise Home against `Start Here.md`. Each command must exit successfully with empty stderr and exactly the 17 expected byte strings. Run the same check under both target interpreters.

Each expected answer uses NFC relative filenames in full lexical order and the independent line parser. The checker compares the compact UTF-8 JSON bytes including the final LF. A failure names the command, fixture and task and gives the first differing byte offset, lengths and exit status.

Fixtures include empty and duplicate pages, mixed stored and deflated members, nested paths that sort differently in a tree walk, non-ASCII names, escapes, LF and carriage returns, invisible separators, NULs, long lines, malformed fences and two deterministic sets of generated Unicode text. The earlier 2,253 parser probes are also represented. Two contain Python surrogate code points that cannot be encoded as ordinary UTF-8. Each such code point becomes U+FFFD. Probes share a file only when a new heading would be visible at the boundary. The line oracle checks that joining preserves the complete sequence of headings.

All ZIP members are ordinary files. The combined logical size of the input files and archives stays below 4 MiB. These fixtures check trusted input and output behavior. They do not establish correctness on every possible document or safety on untrusted archives.
