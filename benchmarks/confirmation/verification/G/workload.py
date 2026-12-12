"""Build a documentation sidebar from tab-separated export records."""

import hashlib
from html import escape
import os
import re
import subprocess


REVISION = "7dcd5d357cf0e5ba598617a386a899664e44ed0a"
README_SHA256 = "c32c4988908d50afdff4f0f050b00d0b7222e7acc1ca709270260b258fb5ad54"


def render(row):
    """Produce one immutable link from a destination, label and current-page bit."""
    target, label, current = row.split("\t")
    marker = ' aria-current="page"' if current == "1" else ""
    return f'<a href="{escape(target)}"{marker}>{escape(label, quote=False)}</a>'


def fresh(records):
    # Decode once per position. Equal strings share neither identity nor a prehash.
    return [record.decode("utf-8") for record in records]


def templates():
    """Two standalone schedules, with just one byte different between them."""
    menu = tuple(
        f"guides/reference/measurement/rolling-windows/section-{i:02d}.html\tSection {i:02d}\t0".encode()
        for i in range(1, 49)
    )
    exact = menu * 96
    pos = len(exact) - 3 * len(menu) - 1
    edited = exact[:pos] + (exact[pos][:-1] + b"1",) + exact[pos + 1:]
    return [("exact", exact), ("late-edit", edited)]


def read_pinned(repo):
    """Read a single local Git object as data, without a checkout or fetch."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_OPTIONAL_LOCKS="0")
    try:
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", str(repo), "cat-file", "blob",
             REVISION + ":README.md"],
            env=env, check=True, capture_output=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit("Pinned README unavailable. Use a full local checkout, "
                         "--readme with the pinned bytes, or --templates-only.") from error


def sidebar(data):
    """Render a menu for each distinct local destination in the pinned README."""
    if hashlib.sha256(data).hexdigest() != README_SHA256:
        raise ValueError("Expected the exact README.md bytes at " + REVISION)
    links = re.findall(r"\[([^\[\]\n]+)\]\(([^()\s]+)\)", data.decode("utf-8"))
    titles = {}
    for label, target in links:
        if ":" not in target and not target.startswith("/") and "\t" not in label:
            titles.setdefault(target, label)
    records = tuple(
        f"{target}\t{label}\t{int(target == page)}".encode("utf-8")
        for page in titles
        for target, label in titles.items()
    )
    return "readme", records
