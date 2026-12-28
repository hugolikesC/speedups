"""Three static-tree controls, including a lazy POSIX prefix cache."""
from functools import cache
import os
from stat import S_ISLNK


def normal(root):
    def contains(base, relative):
        target = (base / relative).resolve()
        return target.is_relative_to(root) and target.exists()
    return contains


def memo(root):
    return cache(normal(root))


def prefix(root):
    """Remember physical base paths and nonsymlink components, plus exact queries."""
    fallback = normal(root)
    root_name = str(root)
    below = root_name.rstrip("/") + "/"
    bases, exists = {}, {}

    @cache
    def contains(base, relative):
        if os.name != "posix" or relative.startswith("/"):
            return fallback(base, relative)
        current = bases.get(base)
        if current is None:
            # Default-true below is safe only for a verified existing base and ancestors.
            try:
                current = bases[base] = str(base.resolve(strict=True))
            except (OSError, RuntimeError, ValueError):
                return fallback(base, relative)
        for part in relative.split("/"):
            if part == "" or part == ".":
                continue
            if part == "..":
                current = current.rpartition("/")[0] or "/"
                continue
            current = current + part if current == "/" else current + "/" + part
            if current in exists:
                continue
            try:
                mode = os.lstat(current).st_mode
            except (FileNotFoundError, NotADirectoryError):
                # Keep the spelling. A subsequent ".." can return to an existing path.
                exists[current] = False
            except (OSError, ValueError):
                return fallback(base, relative)
            else:
                if S_ISLNK(mode):
                    return fallback(base, relative)
                exists[current] = True
        return ((current == root_name or current.startswith(below))
                and exists.get(current, True))
    return contains
