"""Count expected Git work independently of the live cache and measured workers."""
from hashlib import sha256
import json
from pathlib import Path
import re

from snapshot import History, HERE

COMMITS = (HERE / "revisions.txt").read_text(encoding="ascii").splitlines()
PLANS = ("fresh", "resume", "together")


def require(ok, info):
    if not ok:
        raise ValueError(info)


def digest(raw):
    return sha256(raw).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def inventory(root):
    commits = tuple(c.encode("ascii") for c in COMMITS)
    require(len(set(commits)) == len(commits) == 16 and all(
        re.fullmatch(b"[0-9a-f]{40}", c) for c in commits), "commit list")
    source = History(Path(root), commits)
    tables = [source.tree(rev) for rev in source.revisions()]
    unique = sorted(set().union(*(set(table.values()) for table in tables)))
    sizes = {oid: len(raw) for oid, raw in zip(unique, source.blobs(unique), strict=True)}

    def stats(npaths, entries, jobs, before_blobs):
        return dict(paths=npaths, entries=entries, checks=len(jobs),
                    payload_bytes=sum(sizes[oid] for oid in jobs),
                    git_calls=before_blobs + int(bool(jobs)))

    expected = {key: [] for key in PLANS}
    prior, changes, paths, records = {}, [], 0, 0
    for table in tables:
        ids = set(table.values())
        fresh = ids - set(prior.values())
        expected["fresh"].append(stats(len(table), len(table), ids, 1))
        expected["resume"].append(stats(len(table), len(table), fresh, 1))
        add = len(table.keys() - prior.keys())
        drop = len(prior.keys() - table.keys())
        edit = sum(table[key] != prior[key] for key in table.keys() & prior.keys())
        changes.append([add, drop, edit])
        records += add + drop + edit
        paths += len(table)
        prior = table
    expected["together"].append(stats(paths, records, unique, 2))
    listing = [[[p.hex(), table[p].decode("ascii")] for p in sorted(table)] for table in tables]
    return dict(revisions=COMMITS, listings_sha256=digest(encoded(listing)), changes=changes,
                stats=expected)


if __name__ == "__main__":
    import sys
    require(len(sys.argv) == 2, "pass a full local checkout")
    print(json.dumps(inventory(sys.argv[1]), sort_keys=True, indent=2))
