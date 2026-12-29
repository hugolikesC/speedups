"""Exercise the narrow ZIP reader on tiny synthetic fixtures. No measurements."""
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

SCRIPT = Path(__file__).resolve().with_name("lean.py")


def archive(path="é/First.md"):
    stream = io.BytesIO()
    with ZipFile(stream, "w") as out:
        out.writestr(ZipInfo("Speedups Galaxy/" + path), "# title\0\n## C# ##\r", ZIP_STORED)
        out.writestr(ZipInfo("Speedups Galaxy/A.md"), "~~~\n# no\n~~~\n### 末\t##", ZIP_DEFLATED)
    return stream.getvalue()


def launch(path, data, expected):
    path.write_bytes(data)
    run = subprocess.run([sys.executable, "-B", "-S", "-P", "-X", "utf8", str(SCRIPT),
                          "Zip", str(path)], capture_output=True)
    if expected is None:
        if run.returncode == 0 or run.stdout:
            raise ValueError("invalid archive accepted or partial answer written")
    elif run.returncode or run.stderr or run.stdout != expected:
        raise ValueError("wrong result on valid input")


def main():
    good = archive()
    expected = [["A.md", [[3, "末"]]], ["é/First.md", [[1, "title\0"], [2, "C# ##\r"]]]]
    encoded = (json.dumps(expected, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "fixture.zip"
        launch(path, good, encoded)
        central = good.index(b"PK\1\2")
        second = good.index(b"PK\3\4", 1)
        second_size = struct.unpack_from("<I", good, second + 18)[0]
        for pos in (0, 30, second - 1, second, central - second_size,
                    central, central + 16, central + 42, len(good) - 22):
            launch(path, good[:pos] + bytes([good[pos] ^ 1]) + good[pos+1:], None)
        for damaged in (b"", good[:-1], good + b"junk", archive("../escape.md")):
            launch(path, damaged, None)
        if tuple(Path(tmp).iterdir()) != (path,):
            raise ValueError("unexpected extracted file")
    print("Verified mixed ZIP, path checks, corrupt members and no partial output.")


if __name__ == "__main__":
    main()
