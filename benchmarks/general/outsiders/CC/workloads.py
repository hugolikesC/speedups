"""Replay the visibility of selected rows in an expandable asset browser."""

from random import Random


def label():
    return ("Inspect design files while opening and closing project folders",
            "Preview one project in a large asset library")


def _library(rng, projects, min_folders, min_files, visits):
    def draw(n):
        return int(rng.random() * n)

    # Root row and root expansion control are both zero. Each other folder
    # gets a distinct control. A file has a row but no control of its own.
    entries = []
    initial = [1]
    catalog = []
    for _ in range(projects):
        entries.append(((0, 0),))
        project_row = len(entries)
        project_bit = len(initial)
        initial.append(0)
        folders = []
        for _ in range(min_folders + draw(2)):
            entries.append(((project_row, project_bit),))
            folder_row = len(entries)
            folder_bit = len(initial)
            initial.append(draw(2))
            files = []
            for _ in range(min_files + draw(3)):
                entries.append(((folder_row, folder_bit),))
                files.append(len(entries))
            folders.append((folder_bit, files))
        catalog.append((project_bit, folders))

    # Opening a project restores the expansion states of its asset folders.
    # Record a file to inspect after each command. The log is fixed at replay.
    edits = []
    for _ in range(visits):
        project, folders = catalog[draw(len(catalog))]
        start = draw(len(folders))
        folder, files = folders[start]
        focus = files[draw(len(files))]
        edits.append((project, 1, focus))
        for j in range(1 + draw(len(folders))):
            folder, files = folders[(start + j) % len(folders)]
            focus = files[draw(len(files))]
            edits.append((folder, 1, focus))
            if draw(3) == 0:
                edits.append((folder, 0, focus))
        edits.append((project, 0, focus))
    return "rail", tuple(entries), tuple(initial), tuple(edits)


def cases(seed):
    rng = Random(seed)
    return {
        "ordinary": _library(rng, 5, 2, 2, 20),
        "adverse": _library(rng, 14, 3, 5, 1),
    }


def special(payload):
    """Single-parent outlines. Every expansion control on the path must be on."""
    _, entries, initial, edits = payload
    flags = list(initial)
    bits = [1 << i for i in range(len(flags))]
    closed = sum(bit for bit, value in zip(bits, flags) if not value)
    paths = [0]
    for ((parent, control),) in entries:
        paths.append(paths[parent] | bits[control])

    replies = []
    for control, value, watch in edits:
        old = flags[control]
        if old != value:
            flags[control] = value
            closed ^= bits[control]
        replies.append((old, 0 if closed & paths[watch] else 1))
    visible = tuple(0 if closed & needed else 1 for needed in paths)
    return tuple(replies), tuple(flags), visible
