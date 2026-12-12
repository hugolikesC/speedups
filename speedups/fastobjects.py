"""Build or load the optional checked writer for flat UTF-8 JSON objects."""
from __future__ import annotations

from .prebuilt import _load

__all__ = ["build", "load"]


def load(path):
    """Return make() from a trusted, explicitly named local extension file."""
    return _load("_fastobjects", path)


def build(directory):
    """Build in a new or empty directory and return the absolute binary path."""
    from importlib import machinery, resources
    import os
    from pathlib import Path
    import shlex
    import subprocess
    import sys
    import sysconfig
    from tempfile import TemporaryDirectory

    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sys.platform not in ("darwin", "linux")
            or sysconfig.get_config_var("Py_GIL_DISABLED") in (1, "1")):
        raise RuntimeError("requires GIL-enabled CPython 3.10+ on macOS or Linux")
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    if not suffix or not suffix.startswith(".cpython-") or suffix != machinery.EXTENSION_SUFFIXES[0]:
        raise RuntimeError("no regular platform-specific CPython extension suffix")
    name = "_fastobjects" + suffix
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("choose an empty output directory")
    target = root / name
    headers = {sysconfig.get_path(k) for k in ("include", "platinclude")}
    if not any(h and (Path(h) / "Python.h").is_file() for h in headers):
        raise RuntimeError("missing Python.h for this interpreter")
    compiler = shlex.split(os.environ.get("CC") or sysconfig.get_config_var("CC") or "cc")
    if not compiler:
        raise RuntimeError("empty compiler command")
    flags = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
    flags.extend("-I" + h for h in sorted(filter(None, headers)))
    if sys.platform == "darwin":
        sdk = os.environ.get("SDKROOT") or subprocess.check_output(
            ["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True).strip()
        flags.extend(["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"])
    else:
        flags.append("-shared")
    with TemporaryDirectory(dir=root) as folder:
        stage = Path(folder)
        source, output = stage / "objects.c", stage / name
        source.write_bytes(resources.files(__package__).joinpath("objects.c").read_bytes())
        subprocess.run([*compiler, *flags, str(source), "-o", str(output)], check=True, cwd=stage,
                       stdout=sys.stderr, env=dict(os.environ, TMPDIR=folder))
        os.link(output, target)
    return target


if __name__ == "__main__":
    import argparse
    import subprocess

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory")
    args = cli.parse_args()
    try:
        artifact = build(args.directory)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        cli.error(str(error))
    print(artifact)
