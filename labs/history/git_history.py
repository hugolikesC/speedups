"""Read committed blobs via Git plumbing. No checkouts, imports or writes to Git."""

from pathlib import Path
import os
import subprocess
import tempfile

# Oldest first. Verify the first-parent chain in each measured run.
PINNED = tuple(b"""
aa357e7af12ff227ccb68c90d507aa5726014a01
e28835cc2b0d0aa1d36b77d0e83bac28f60967a6
81a61ade705ae233f52947b40123eb0c8e5ce885
66e286c2bf805b9f32dfec6ccce42761ac080d1e
da704e1873922a0b7e90f4e1c50ee93360a88ef9
b0b05bf3a65451d1fe0663f61581d8fbb9d8acfc
0dc8f1b2c6d320034db26891976a1659bb346faa
67fc63cda43984ed26d56ceb21b991f820249e41
7d9c99d85e332ba016db2ad4ec15d48cb86581dd
8d65091de2ef0ef416c3b5a7a84f44c4ff1ad756
df10f2f4d103fcb7043e323c74b4738148cfdd09
f56268ac6d3fcd3fe210c255e2826dc53c8934d7
bd4cd4c349d020ed17cb3e4505f99f28e55f57e8
95fc691a0facf3556fb862f865ab6c3d56e632b7
7c5bf2d7ef049a054bf46f6a941c960f88978334
7dcd5d357cf0e5ba598617a386a899664e44ed0a
""".split())
REGULAR = (b"100644", b"100755")


def records(data):
    if data and not data.endswith(b"\0"):
        raise ValueError("Truncated Git records")
    return data.split(b"\0")[:-1]


def parse_tree(data):
    tree = {}
    for entry in records(data):
        header, path = entry.split(b"\t", 1)
        mode, kind, oid = header.split()
        if mode in REGULAR and kind == b"blob" and path.endswith(b".py"):
            tree[path] = oid
    return tree


def parse_changes(data, targets):
    """Parse --raw --no-renames -z records. A move gives a deletion and an add."""
    changes = []
    tokens = iter(records(data))
    for line in tokens:
        if not line.startswith(b":"):
            if len(changes) >= len(targets) or line != targets[len(changes)]:
                raise ValueError("Unexpected revision in Git diff")
            changes.append({})
            continue
        old, new, _, oid, status = line[1:].split()
        path = next(tokens, None)
        if not changes or not path or status not in (b"A", b"D", b"M", b"T"):
            raise ValueError("Unexpected Git change")
        if path.endswith(b".py"):
            if new in REGULAR:
                changes[-1][path] = oid
            elif old in REGULAR:
                changes[-1][path] = None
    if len(changes) != len(targets):
        raise ValueError("Missing revision in Git diff")
    return changes


class History:
    def __init__(self, root, commits=PINNED):
        root = Path(root).resolve()
        self.commits = commits
        self.cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
                    "-C", str(root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false"]
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.calls = 0

    def _read(self, *args, data=b""):
        self.calls += 1
        return subprocess.run([*self.cmd, *args], input=data, stdout=subprocess.PIPE,
                              env=self.env, check=True).stdout

    def revisions(self):
        raw = self._read("rev-list", "--first-parent", f"--max-count={len(self.commits)}",
                         self.commits[-1].decode())
        if tuple(reversed(raw.splitlines())) != self.commits:
            raise ValueError("This checkout lacks the pinned first-parent chain")
        return self.commits

    def tree(self, rev):
        return parse_tree(self._read("ls-tree", "-rz", "--full-tree", rev.decode()))

    def changes(self, revs, batched):
        def group(span):
            edges = b"".join(new + b" " + old + b"\n" for old, new in zip(span, span[1:]))
            raw = self._read("diff-tree", "--stdin", "--always", "-z", "-r", "--raw",
                             "--no-abbrev", "--no-renames", "--no-ext-diff",
                             "--no-textconv", data=edges)
            return parse_changes(raw, span[1:])

        if batched and len(revs) > 1:
            yield from group(revs)
        else:
            for i in range(1, len(revs)):
                yield from group(revs[i-1:i+1])

    def blobs(self, ids):
        if not ids:
            return
        # Spool only IDs, then stream payloads from a single Git process.
        with tempfile.TemporaryFile() as names:
            names.writelines(oid + b"\n" for oid in ids)
            names.seek(0)
            self.calls += 1
            cmd = [*self.cmd, "cat-file", "--batch"]
            with subprocess.Popen(cmd, stdin=names, stdout=subprocess.PIPE, env=self.env) as proc:
                stream = proc.stdout
                for oid in ids:
                    header = stream.readline().split()
                    if len(header) != 3 or header[:2] != [oid, b"blob"]:
                        raise ValueError("Missing or unexpected Git blob")
                    size = int(header[2])
                    payload = stream.read(size)
                    if len(payload) != size or stream.read(1) != b"\n":
                        raise ValueError("Truncated Git blob")
                    yield payload
                if stream.read(1) or proc.wait():
                    raise ValueError("Unexpected cat-file output or exit status")
