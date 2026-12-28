"""Batch local-link existence checks against a stable, trusted file tree."""
from __future__ import annotations

import os
from pathlib import Path
import stat
from weakref import ref


# Store nodes for directories and singletons for other observations.
_LEAF = object()
_SLOW = object()
_MISSING = object()


class _Directory:
    __slots__ = ("path", "up", "children", "__weakref__")

    def __init__(self, path, up=None):
        self.path = path
        self.up = ref(up) if up is not None else None
        self.children = {}

    def observe(self, name):
        """One metadata read for a previously unseen ordinary child."""
        path = self.path + name
        try:
            mode = os.lstat(path).st_mode
        except FileNotFoundError:
            value = _MISSING
        except (OSError, ValueError):
            value = _SLOW
        else:
            if stat.S_ISLNK(mode):
                value = _SLOW
            elif stat.S_ISDIR(mode):
                value = _Directory(path + "/", self)
            else:
                value = _LEAF
        self.children[name] = value
        return value


class PathIndex:
    """Reuse verified path prefixes within one unchanged directory tree.

    Give the constructor a directory. For each check give contains() an
    absolute base Path and a path string. The reference test resolves their
    join without strict mode, then checks containment under the canonical
    root and existence. Paths with symlinks and unusual components use
    pathlib directly. Recreate this object or call clear() after changes.

    Intended for offline checks on a trusted, quiescent checkout. Never use
    this cache for authorizing file access. A cached answer can be stale.
    Use a single caller and keep the current working directory unchanged.
    """

    __slots__ = ("root", "_start", "_bases")

    def __init__(self, root: Path):
        root = Path(root).resolve(strict=True)
        if not root.is_dir():
            raise NotADirectoryError(str(root))
        self.root = root
        self.clear()

    def clear(self) -> None:
        """Forget every observation below the root, including missing names."""
        self._start = _Directory(str(self.root).rstrip("/") + "/")
        self._bases = {self.root: self._start}

    @staticmethod
    def _walk(node, parts):
        for name in parts:
            if not name or name == ".":
                continue
            if node is _SLOW or node is _MISSING or node is _LEAF:
                # In particular, a missing component followed by '..' can
                # resolve to an existing target with strict=False.
                return _SLOW
            if name == "..":
                if node.up is None:
                    return _SLOW
                node = node.up()
                continue
            child = node.children.get(name)
            if child is None:
                child = node.observe(name)
            node = child
        return node

    def _base(self, base):
        try:
            relative = base.relative_to(self.root)
        except ValueError:
            node = _SLOW
        else:
            node = self._walk(self._start, relative.parts)
            if not isinstance(node, _Directory):
                node = _SLOW
        self._bases[base] = node
        return node

    def contains(self, base: Path, relative: str) -> bool:
        """Test whether the resolved target exists at or below the root."""
        if not isinstance(base, Path) or type(relative) is not str:
            raise TypeError("expected a pathlib.Path and a plain str")
        if not base.is_absolute():
            raise ValueError("base must be absolute")
        if os.name == "posix" and not relative.startswith("/"):
            node = self._bases.get(base)
            if node is None:
                node = self._base(base)
            if node is not _SLOW:
                target = self._walk(node, relative.split("/"))
                if target is not _SLOW:
                    return target is not _MISSING
        resolved = (base / relative).resolve()
        return resolved.is_relative_to(self.root) and resolved.exists()
