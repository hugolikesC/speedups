# Reuse path checks within a stable tree

A documentation checker resolves many relative links below one repository root. Many different targets share the same parent directories. `PathIndex` remembers the directory entries it has already checked for the duration of a pass.

~~~python
from pathlib import Path
from speedups.pathindex import PathIndex

root = Path.cwd().resolve()
links = PathIndex(root)
for relative in ("../README.md", "ranking.md", "revisions.md"):
    print(relative, links.contains(root / "docs", relative))
~~~

The base is an absolute `pathlib.Path` and the link is an ordinary string with any URL decoding already done. A directory or a file can be a valid target. The result has the meaning of this reference expression using the canonical root.

~~~python
def check(root, base, relative):
    resolved = (base / relative).resolve()
    return resolved.is_relative_to(root) and resolved.exists()
~~~

Use one index per pass and one caller at a time. The root must be an existing, readable directory when the index is constructed. The working directory, root, permissions, mounts and directory contents must remain stable during a pass. After edits, call `links.clear()` or construct a fresh index. Recreate it if the root changes. Cached answers include missing files. **Do not use an index to authorize file access.** It is designed for offline checks on trusted, static project data.

## How work is shared

On POSIX, the first visit to an ordinary child checks its metadata without following links. Later paths through the same prefix reuse that observation. When a link walks up a verified directory, the index can return to its known parent. A symlink may lead somewhere else, so lexical simplification of a path containing a symlink and `..` can change the answer. The implementation resolves those requests using the reference expression. It also takes this fallback for unusual paths, ambiguous intermediate elements, absolute targets and non-POSIX systems.

The index retains state for the distinct base paths and names it visits. It does not enumerate unrelated directories. A large number of unique links can cost more memory than separate calls. With only one recurring target, caching the final answer by the full path can be simpler.

Run the differential tests from a trusted checkout with `python3 -B -m unittest discover -s tests -p 'test_pathindex.py'`. They include missing targets, non-ASCII names, shared prefixes, symlink aliases where available, refresh after edits and paths that leave the root.
