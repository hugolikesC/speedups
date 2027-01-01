"""Verify a saved release directory without installing or running its contents."""
from argparse import ArgumentParser
from collections import defaultdict
from csv import DictReader, Error as CSVError
from hashlib import sha256
from pathlib import Path
from re import fullmatch

HERE = Path(__file__).resolve().parent
URL = "https://github.com/hugolikesC/speedups/releases/download/"
HEADER = ["release", "commit", "file", "bytes", "sha256", "url"]


def require(test, message):
    if not test:
        raise ValueError(message)


def records():
    releases = defaultdict(dict)
    sources = {}
    with (HERE / "files.tsv").open("r", encoding="ascii", newline="") as f:
        rows = DictReader(f, delimiter="\t")
        require(rows.fieldnames == HEADER, "Unexpected file list header")
        for row in rows:
            require(None not in row and None not in row.values(), "Incomplete row")
            tag, name = row["release"], row["file"]
            for part in (tag, name):
                require(fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", part), "Unusable name")
            require(row["url"] == URL + tag + "/" + name, "Unexpected address for " + name)
            require(fullmatch("[a-f0-9]{40}", row["commit"]), "Bad source revision")
            require(sources.setdefault(tag, row["commit"]) == row["commit"], "Mixed revisions")
            require(fullmatch("[a-f0-9]{64}", row["sha256"]), "Bad checksum")
            require(name not in releases[tag], "Repeated name " + name)
            require(fullmatch("[1-9][0-9]*", row["bytes"]), "Bad size")
            releases[tag][name] = (int(row["bytes"]), row["sha256"])
    require(releases, "Empty file list")
    for tag, entries in releases.items():
        require("SHA256SUMS" in entries, "Missing checksum list for " + tag)
    return releases


def verify(directory, tag, files):
    require(directory.is_dir() and not directory.is_symlink(), "Missing directory " + tag)
    for name, (size, expected) in files.items():
        path = directory / name
        require(path.is_file() and not path.is_symlink(), "Missing file " + str(path))
        require(path.stat().st_size == size, "Wrong size for " + str(path))
        digest = sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                digest.update(block)
        require(digest.hexdigest() == expected, "Checksum mismatch for " + str(path))
    # Check the contents of the release's own checksum list separately.
    listed = {}
    for line in (directory / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        if not line:
            continue
        digest, entry = line.split(None, 1)
        require(entry not in listed, "Repeated manifest entry " + entry)
        listed[entry] = digest
    require(listed == {k:v[1] for k,v in files.items() if k != "SHA256SUMS"},
            "File list differs from the published checksums for " + tag)
    return len(files), sum(size for size, _ in files.values())


def wheel_records(path):
    """Check the SHA-256 RECORD format used by this project's wheels."""
    from base64 import urlsafe_b64encode
    from csv import reader
    from io import StringIO
    from zipfile import BadZipFile, ZipFile

    try:
        with ZipFile(path) as wheel:
            names = [f.filename for f in wheel.infolist() if not f.is_dir()]
            files = set(names)
            require(len(files) == len(names), "Duplicate wheel member")
            manifests = [f for f in names if f.endswith(".dist-info/RECORD")]
            require(len(manifests) == 1, "Expected one wheel RECORD")
            record = manifests[0]
            rows = reader(StringIO(wheel.read(record).decode("utf-8"), newline=""), strict=True)
            seen = set()
            for name, digest, size in rows:
                require(name in files and name not in seen, "Unexpected wheel entry " + name)
                seen.add(name)
                if name == record:
                    require(digest == size == "", "RECORD must omit its own checksum and size")
                    continue
                require(size == str(wheel.getinfo(name).file_size), "Wrong member size " + name)
                actual = sha256()
                with wheel.open(name) as f:
                    for block in iter(lambda: f.read(1 << 20), b""):
                        actual.update(block)
                encoded = urlsafe_b64encode(actual.digest()).decode("ascii").rstrip("=")
                require(digest == "sha256=" + encoded, "Wrong member checksum " + name)
            require(seen == files, "Incomplete wheel RECORD")
            return len(files) - 1
    except (BadZipFile, CSVError, ValueError) as error:
        raise ValueError(f"{path.name} — {error}") from error


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="archive root, or a single release with --tag")
    parser.add_argument("--tag", help="verify one named release in the supplied directory")
    parser.add_argument("--wheel-records", action="store_true",
                        help="also check member hashes inside the listed Python wheels")
    args = parser.parse_args()
    releases = records()
    if args.tag is not None:
        if args.tag not in releases:
            parser.error("unknown release")
        releases = {args.tag: releases[args.tag]}
    wheels = []
    count = size = 0
    for tag, files in releases.items():
        directory = args.directory if args.tag else args.directory / tag
        n, b = verify(directory, tag, files)
        count += n
        size += b
        if args.wheel_records:
            wheels.extend(directory / f for f in files if f.endswith(".whl"))
    noun = "release" if len(releases) == 1 else "releases"
    print(f"Verified {len(releases)} {noun}, {count} files and {size:,} bytes")
    if args.wheel_records:
        entries = sum(wheel_records(path) for path in wheels)
        noun = "wheel" if len(wheels) == 1 else "wheels"
        print(f"Verified {len(wheels)} {noun} and {entries:,} payload records")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, CSVError) as error:
        raise SystemExit(str(error)) from None
