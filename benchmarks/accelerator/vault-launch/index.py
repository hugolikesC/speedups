"""One complete command. Run against a trusted, pristine Speedups Galaxy copy."""
import json
import os
import sys
import unicodedata


def normalized(path):
    return unicodedata.normalize("NFC", path)


def read_pages(task, source):
    if task == "Zip":
        from zipfile import ZipFile
        prefix = "Speedups Galaxy/"
        with ZipFile(source) as archive:
            files = sorted((normalized(name[len(prefix):]), name)
                           for name in archive.namelist()
                           if name.startswith(prefix) and name.endswith(".md"))
            return [p for p, _ in files], tuple(archive.read(n).decode() for _, n in files)
    if task == "Home":
        files = [("Start Here.md", os.path.join(source, "Start Here.md"))]
    elif task == "Folder":
        files = []
        for folder, _, entries in os.walk(source):
            for name in entries:
                if name.endswith(".md"):
                    path = os.path.join(folder, name)
                    relative = os.path.relpath(path, source)
                    files.append((normalized(relative), path))
        files.sort()
    else:
        raise ValueError("Unknown task")
    pages = []
    for _, path in files:
        with open(path, "rb") as f:
            pages.append(f.read().decode())
    return [p for p, _ in files], tuple(pages)


def main():
    arm, modules, task, source = sys.argv[1:]
    if "re" not in sys.modules:
        raise RuntimeError("Expected the JSON reader to load re")
    sys.path.insert(0, modules)
    if arm == "Native":
        from _fastheadings import batch
    elif arm == "Reference":
        from _refheadings import headings
    elif arm == "DL":
        from _dlheadings import headings
    else:
        raise ValueError("Unknown scanner")
    paths, pages = read_pages(task, source)
    results = batch(pages) if arm == "Native" else tuple(map(headings, pages))
    rows = list(zip(paths, results, strict=True))
    text = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    sys.stdout.buffer.write((text + "\n").encode())


if __name__ == "__main__":
    main()
