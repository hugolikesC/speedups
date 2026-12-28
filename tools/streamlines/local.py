"""Read ordinary local files without resolving symlinks in the supplied path."""

from contextlib import contextmanager
from fnmatch import fnmatchcase
import os
from pathlib import Path
import stat


@contextmanager
def _folder(path):
    if not (hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW")
            and os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
            and os.stat in os.supports_follow_symlinks and os.listdir in os.supports_fd):
        raise RuntimeError("requires POSIX directory descriptors and O_NOFOLLOW")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor or ".", flags)
    try:
        for part in path.parts[1 if path.anchor else 0:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def directory_files(directory, pattern: str = "*") -> tuple[Path, ...]:
    """List regular files in filesystem byte order. Do not traverse subdirectories."""
    if not os.fspath(directory):
        raise ValueError("directory cannot be empty")
    if type(pattern) is not str:
        raise TypeError("pattern must be a string")
    if not pattern or "/" in pattern:
        raise ValueError("pattern must be a nonempty basename glob")
    path = Path(directory)
    result = []
    with _folder(path) as folder:
        for name in sorted(os.listdir(folder), key=os.fsencode):
            if not fnmatchcase(name, pattern):
                continue
            mode = os.stat(name, dir_fd=folder, follow_symlinks=False).st_mode
            if stat.S_ISDIR(mode):
                continue
            if not stat.S_ISREG(mode):
                raise ValueError(f"expected regular files only, found {name!r}")
            result.append(path / name)
    if not result:
        raise ValueError("no matching regular files")
    return tuple(result)


def _identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def read_version(path: Path) -> bytes:
    """Check before opening and again on the descriptor. Fail on detectable changes."""
    if not path.name:
        raise ValueError("expected a file path")
    with _folder(path.parent) as folder:
        before = os.stat(path.name, dir_fd=folder, follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"expected a regular file at {str(path)!r}")
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or _identity(before) != _identity(info):
                raise OSError("input changed before reading")
            with os.fdopen(fd, "rb", closefd=False) as source:
                data = source.read()
            if len(data) != info.st_size or _identity(info) != _identity(os.fstat(fd)):
                raise OSError("input changed during reading")
            return data
        finally:
            os.close(fd)
