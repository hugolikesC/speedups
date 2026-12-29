# Install the heading scanner without compiling it

[Download the prebuilt wheels and checksums](https://github.com/hugolikesC/speedups/releases/tag/headings-v1.0.0).

Each local `speedups-headings` 1.0.0 wheel contains one extension, `_fastheadings`, and three metadata files. Choose a wheel matching a regular GIL-enabled Apple silicon CPython 3.10 through 3.15. Each targets macOS 11.0 arm64. Your Python itself may require a newer system. Intel, Rosetta, debug and free-threaded builds are outside this set.

The extension uses the same [C source](fastheadings.c) and [two functions](native-method.md) as the local experiment. The wheel build uses different compiler flags and produces different binary bytes. The [study results](RESULTS.md) measure the study's own local builds. They give no direct measurement of wheel performance or installation time.

## Use a trusted local wheel

This example assumes CPython 3.13, a local file in the current directory and a Python distribution with bundled `venv` and `ensurepip`. Verify the hash against a trusted copy of this guide before installing. Save the following commands in a shell script and run it from the wheel directory. The installation runs offline.

```sh
set -e
wheel="$PWD/speedups_headings-1.0.0-cp313-cp313-macosx_11_0_arm64.whl"
expected=b63f9a39b2f9c92530a2508b9942bdc9373fd39eb534abf9ace15c800d439a17
printf '%s  %s\n' "$expected" "$wheel" | /usr/bin/shasum -a 256 -c -
envdir=$(mktemp -d)
printf 'Environment in %s\n' "$envdir"
python3.13 -IB -m venv "$envdir"
python="$envdir/bin/python"
"$python" -IB -m pip --isolated --disable-pip-version-check install \
  --no-index --no-deps --no-cache-dir "$wheel"
"$python" -IB -c 'import _fastheadings as h; print(h.batch(("# One", "## Two")))'
```

The result is `(((1, 'One'),), ((2, 'Two'),))`. Call `h.headings(text)` on a plain string or `h.batch(pages)` on a plain tuple of plain strings. The extension scans each occurrence independently and holds the GIL. Installation and the first import still cost time.

## Local build fingerprints

Each filename follows `speedups_headings-1.0.0-cp313-cp313-macosx_11_0_arm64.whl` with both `cp313` fields changed to the code shown below.

| CPython | Code | Wheel SHA-256 |
|---|---|---|
| 3.10.22 | cp310 | `e75fac37bb2e46f224e63b69dadc66938537ea20762b8cc532931ce899a2c9cb` |
| 3.11.17 | cp311 | `e4f16e55e091521edf30a307763f1b66bcb2405032e011e15b6b622667aa773c` |
| 3.12.15 | cp312 | `7085263405f72880244480977c566c3361e240dddfe74cdaf87ece9540a33d3e` |
| 3.13.18 | cp313 | `b63f9a39b2f9c92530a2508b9942bdc9373fd39eb534abf9ace15c800d439a17` |
| 3.14.8 | cp314 | `ac18223febce122ee9cb7cb7c970cc11e94c70b8baaf4f49c069f4e9eb792210` |
| 3.15.3 | cp315 | `f28fac645b3883e392ac2b771f05e6f7d96c70b0c0835607f1b3f25a27fd8838` |

These builds used macOS 27.3, Apple Clang 21.0.0 (clang-2100.4.1.1) and SDK 27.2. On that host each wheel installed offline in a separate temporary virtual environment and matched the [reference](../headings/reference.py) on 13,205 test pages through both functions. The tests also checked rejected calls, error recovery and input reference counts. The deployment target comes from the binary's load commands. Earlier operating systems have no test coverage here.

## Inspect or rebuild

From this directory in a trusted source tree, set `python`, `wheel` and `expected` to the environment’s Python executable, the absolute wheel path and the trusted digest from the installation step. The first command checks the archive without importing the extension. The last command loads and tests the installed code.

```sh
"$python" -IBS check_wheel.py "$wheel" --sha256 "$expected"
site=$("$python" -IB -c 'import sysconfig; print(sysconfig.get_path("platlib"))')
"$python" -IBS check_native.py "$site"
```

The static check requires Apple's command line tools. It checks the running interpreter's ABI, exact archive contents and order, metadata, `RECORD` hashes, native architecture, deployment target, library dependencies, module identifier, exported symbol and ad-hoc signature. It screens for embedded local paths. An ad-hoc signature carries no publisher identity. Omitting `--sha256` skips comparison against a trusted digest.

To build, put `build_wheel.py`, `check_wheel.py` and the unchanged `fastheadings.c` together. Use matching Python headers and Apple's command line tools. From that directory run

```sh
out=$(mktemp -d)
python3.13 -IBS build_wheel.py --outdir "$out"
printf 'Wheel directory %s\n' "$out"
```

The builder verifies the source digest, compiles twice in separate clean directories, requires identical extension bytes and checks the wheel before writing a new file. It prints the digest and filename. Changing the toolchain, SDK or headers can change the digest. The optional `--module-dir DIR` reads only the expected extension in a trusted directory and requires byte equality to both fresh builds. Adjacent controls stay outside the wheel.
