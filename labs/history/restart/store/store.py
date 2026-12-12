"""Single-snapshot result store for a local, trusted Git history reader."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


FILENAME = "speedups-history.cache"
_MAGIC = b"speedups-history-v1 "
_HEADER = re.compile(re.escape(_MAGIC) + rb"([0-9a-f]{64}) ([0-9a-f]{64})\n")
_OID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def _namespace(namespace):
    if type(namespace) is not str or not re.fullmatch("[0-9a-f]{64}", namespace):
        raise ValueError("expected a 64-digit lowercase hex namespace")
    return namespace.encode("ascii")


def _answer(value, nested=False):
    if type(value) is int or type(value) is str or (nested and value is None):
        return
    if type(value) is not list:
        raise ValueError("expected strings, integers or lists, with null only inside lists")
    for child in value:
        _answer(child, True)


def _validate(values):
    if type(values) is not dict:
        raise ValueError("expected a dictionary of blob results")
    for oid, value in values.items():
        if type(oid) is not str or not _OID.fullmatch(oid):
            raise ValueError("expected a full lowercase Git object ID")
        _answer(value)


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate blob ID")
    return result


def _digest(tag, payload):
    digest = hashlib.sha256(_MAGIC + tag + b" ")
    digest.update(payload)
    return digest.hexdigest().encode("ascii")


def _read(path, *, header_only=False):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise ValueError(f"expected a regular cache file at {path}")
    with path.open("rb") as stream:
        match = _HEADER.fullmatch(stream.readline(len(_MAGIC) + 130))
        if not match:
            raise ValueError(f"invalid or incompatible cache header at {path}")
        if header_only:
            return None
        tag, digest = match.groups()
        payload = stream.read()
    if _digest(tag, payload) != digest:
        raise ValueError(f"cache checksum mismatch at {path}")
    return tag, payload


def load(directory: Path, namespace: str) -> dict[str, object]:
    """Return a fresh snapshot or {} for a missing file or another namespace."""
    tag = _namespace(namespace)
    path = Path(directory) / FILENAME
    snapshot = _read(path)
    if snapshot is None or snapshot[0] != tag:
        return {}
    try:
        values = json.loads(snapshot[1].decode("utf-8", "surrogatepass"),
                            object_pairs_hook=_unique)
        _validate(values)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"invalid cache payload at {path}") from exc
    return values


def save(directory: Path, namespace: str, values: dict[str, object]) -> None:
    """Atomically replace this directory's entire result snapshot."""
    tag = _namespace(namespace)
    try:
        _validate(values)
        payload = json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8", "surrogatepass"
        )
    except RecursionError as exc:
        raise ValueError("cyclic or excessively nested result") from exc

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / FILENAME
    _read(path, header_only=True)  # Only replace a recognized file, even on cold saves.
    header = _MAGIC + tag + b" " + _digest(tag, payload) + b"\n"
    tmp = tempfile.NamedTemporaryFile(dir=directory, prefix=FILENAME + ".", delete=False)
    try:
        with tmp:
            tmp.write(header)
            tmp.write(payload)
        os.replace(tmp.name, path)
    except BaseException:
        Path(tmp.name).unlink(missing_ok=True)
        raise
