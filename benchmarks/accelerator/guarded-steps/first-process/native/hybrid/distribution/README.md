# Packaging the first-use loop tools

The [user guide](USAGE.md) covers the two commands and Python interfaces. This directory also contains [a runnable example](example.py), [a rule file](position.py), [dependency inventory](notices.py) and [archive builder](pack.py). The binary bundle contains the command-line pair, Python interfaces, C header, examples, checksums and dependency notices. The wheel contains only the CPython interfaces, their native library, metadata and dependency notices.

## Make a local build

Use the locked sources of both commands, a standard GIL-enabled CPython installation with headers, a local Rust toolchain with library documentation and an ordinary C toolchain. The following example is for an Apple Silicon Mac. Run it from this directory with a new build folder. Paths below are relative to this file.

~~~sh
mkdir build
out="$PWD/build"
cargo build --release --locked --manifest-path ../Cargo.toml --target-dir "$out/target"
cargo build --release --locked --manifest-path ../../Cargo.toml --target-dir "$out/target"
cargo metadata --format-version=1 --locked --manifest-path ../Cargo.toml \
    --filter-platform aarch64-apple-darwin > "$out/metadata.json"
python3 -IBS -bb ../binding/build.py --library "$out/target/release/libstepfast.dylib" --dest "$out/python"
python3 -IBS -bb ../binding/verify.py "$out/python"
cp "$out/target/release/stepfast" "$out/target/release/steprun" "$out/python/"
cp ../binding/ordinary/instant_loop.py "$out/python/"
python3 -IBS -bb ../binding/ordinary/test.py "$out/python"
python3 -IBS -bb notices.py "$out/metadata.json" "$out/notices"
python3 -IBS -bb pack.py macos-arm64 "$out/python" "$out/python" "$out/notices" "$out/artifacts"
~~~

For a Linux ARM64 build, substitute `aarch64-unknown-linux-gnu` for the Rust target, `libstepfast.so` for the dynamic library and `linux-aarch64` for the archive platform. An ordinary Linux platform tag carries no manylinux compatibility claim. Only package a build made on the matching platform. Use the signed library copy produced by the CPython build script in both locations on macOS.

## Paths and checks

The packager rejects common local path prefixes in binaries. For a distribution build set `CARGO_ENCODED_RUSTFLAGS` before compiling with remap flags for the Cargo source cache, checkout root and home. For example, in a Bash shell with `CARGO_HOME` and `project` set to absolute paths, use the following.

~~~sh
export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=$CARGO_HOME/registry/src=registry"$'\x1f'"--remap-path-prefix=$project=project"$'\x1f'"--remap-path-prefix=$HOME=home"
~~~

Build with a fresh target folder. Inspect linked libraries and paths, install the wheel into a clean local environment, compare the files to the binaries used for testing and repeat both Python verifiers on the installed directory. The package builder gives deterministic archive metadata for given inputs. Native compilers and linkers can still emit different binaries. The measurement records pin the exact binaries used in each session.
