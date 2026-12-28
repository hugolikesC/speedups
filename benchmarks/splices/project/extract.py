"""Reconstruct the byte-edit fixture from two paths in a trusted local Git tree."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess

TIP = "b2786e1474ee11a559cd449b5780667b6fa75023"
FILES = ("tools/verify.py", "reports/README.md")


def _git(root, *args, data=b""):
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_NO_REPLACE_OBJECTS": "1",
           "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "",
           "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0",
           "GIT_CEILING_DIRECTORIES": str(root.parent)}
    command = ["git", "--no-pager", "-C", str(root), "-c", "core.fsmonitor=false",
               "-c", "core.hooksPath=" + os.devnull, "-c", "protocol.allow=never",
               "-c", "gc.auto=0", *args]
    return subprocess.run(command, input=data, env=env, capture_output=True,
                          check=True).stdout


def versions(root, ids, name):
    specs = [c + b":" + name.encode("ascii") for c in ids]
    info = _git(root, "cat-file", "--batch-check=%(objectname) %(objecttype)",
                data=b"\n".join(specs) + b"\n").splitlines()
    changed = []
    for c, spec, line in zip(ids, specs, info, strict=True):
        if line == spec + b" missing":
            if changed:
                raise ValueError("unexpected missing file after creation")
            continue
        if not re.fullmatch(rb"[a-f0-9]{40} blob", line):
            raise ValueError("expected a complete local SHA-1 history")
        oid = line[:40]
        if not changed or oid != changed[-1][1]:
            changed.append((c, oid))
    if not changed:
        raise ValueError("file never found")
    data = b"".join(oid + b"\n" for _, oid in changed)
    stream = BytesIO(_git(root, "cat-file", "--batch", data=data))
    for c, oid in changed:
        actual, kind, length = stream.readline().split()
        if actual != oid or kind != b"blob":
            raise ValueError("blob mismatch")
        content = stream.read(int(length))
        if len(content) != int(length) or stream.read(1) != b"\n":
            raise ValueError("bad blob framing")
        yield c.decode("ascii"), content
    if stream.read(1):
        raise ValueError("unexpected trailing object")


def splice(old, new):
    first, tail = 0, 0
    limit = min(len(old), len(new))
    while first < limit and old[first] == new[first]:
        first += 1
    while first + tail < limit and old[-1 - tail] == new[-1 - tail]:
        tail += 1
    return first, len(old) - tail, new[first:len(new) - tail]


def extract(root):
    root = root.resolve(strict=True)
    ids = _git(root, "rev-list", "--first-parent", "--reverse", TIP).splitlines()
    if (len(ids) != 183 or ids[-1].decode("ascii") != TIP or
            any(not re.fullmatch(rb"[a-f0-9]{40}", c) for c in ids)):
        raise ValueError("incomplete first-parent history")
    rows = [["byte-edits-v1", TIP]]
    for name in FILES:
        previous = None
        for commit, content in versions(root, ids, name):
            row = [name, commit, sha256(content).hexdigest()]
            if previous is None:
                piece = content
            else:
                start, stop, piece = splice(previous, content)
                row.extend((start, stop))
            # All selected byte fragments happen to be complete UTF-8 here.
            row.append(piece.decode("utf-8"))
            rows.append(row)
            previous = content
    return b"".join(json.dumps(r, ensure_ascii=True, separators=(",", ":")).encode("ascii")
                    + b"\n" for r in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="local repository containing the pinned commit")
    parser.add_argument("--out", type=Path, help="create a new file instead of checking the fixture")
    args = parser.parse_args()
    payload = extract(args.root)
    if args.out:
        with args.out.open("xb") as f:
            f.write(payload)
    elif payload != Path(__file__).with_name("history.jsonl").read_bytes():
        raise ValueError("fixture differs from Git")
    print(sha256(payload).hexdigest())


if __name__ == "__main__":
    main()
