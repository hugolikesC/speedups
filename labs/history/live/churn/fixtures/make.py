"""Make a small, fixed history in a new local SHA-1 bare repository."""

import os
from pathlib import Path
import subprocess


def _environment():
    # Never inherit another repository's object store, refs, templates or config.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_ATTR_NOSYSTEM="1", LC_ALL="C")
    return env


def _write(out, size, width):
    padding = memoryview(b"x" * size)
    out.write(b"feature done\n")
    for r in range(8):
        who = f"Fixture <fixture@example.invalid> {1700000000 + r} +0000"
        message = f"Fixture {r}\n".encode("ascii")
        out.write((f"commit refs/heads/main\nmark :{r + 1}\n"
                   f"author {who}\ncommitter {who}\n"
                   f"data {len(message)}\n").encode("ascii"))
        out.write(message)
        out.write(b"\n")
        if r:
            out.write(f"from :{r}\n".encode("ascii"))
        indices = range(32) if r == 0 or width == 32 else (4 * r,)
        for i in indices:
            path = f"group_{i // 4:02d}/module_{i:02d}.py"
            prefix = (f"VALUE = {32 * r + i}\n\n\n"
                      f"def function_{i:02d}_v{r}():\n    return VALUE\n\n#").encode("ascii")
            out.write(f"M 100644 inline {path}\ndata {size}\n".encode("ascii"))
            out.write(prefix)
            out.write(padding[:size - len(prefix) - (4 + r)])
            out.write(b"\n" * (4 + r))  # Six prior LF bytes give 10 + r lines.
            out.write(b"\n")  # Packet separator, outside the source.
        out.write(b"\n")
    out.write(b"done\n")


def create(root: Path, size: int, width: int) -> list[str]:
    """Create eight commits, returning full lowercase IDs in chronological order."""
    if type(size) is not int or size not in (4096, 131072, 1048576):
        raise ValueError("size must be 4096, 131072 or 1048576")
    if type(width) is not int or width not in (1, 32):
        raise ValueError("width must be 1 or 32")
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    env = _environment()
    subprocess.run(["git", "init", "--bare", "--quiet", "--template=",
                    "--initial-branch=main", "--object-format=sha1", "."],
                   cwd=root, env=env, check=True)
    git = ["git", "--git-dir=."]
    args = [*git, "fast-import", "--quiet", "--depth=0", "--date-format=raw"]
    with subprocess.Popen(args, cwd=root, env=env, stdin=subprocess.PIPE) as child:
        _write(child.stdin, size, width)
    if child.returncode:
        raise subprocess.CalledProcessError(child.returncode, args)
    ids = subprocess.check_output([*git, "rev-list", "--first-parent", "--reverse", "HEAD"],
                                  cwd=root, env=env).decode("ascii").splitlines()
    if len(ids) != 8:
        raise RuntimeError("incomplete fixture history")
    return ids
