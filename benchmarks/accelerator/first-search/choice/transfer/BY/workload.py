"""Mesh inspection logs from exports of a fictional modular loader model.

Artists search for part-specific warnings from a repair checklist. Two known
defects recur in separate exports. Other instances rarely trigger a warning,
and the checklist still includes faults cleared in an earlier revision.
"""

from random import Random


_ASSEMBLIES = (
    "chassis", "cab", "boom", "bucket", "hoist", "gearbox", "engine",
    "left_track", "right_track", "fuel_tank", "winch", "counterweight",
)
_PARTS = (
    "panel", "pin", "bracket", "bolt", "collar", "housing", "cover",
    "bushing", "flange", "plate", "brace", "hinge",
)
_WARNINGS = (
    "open boundary", "non-manifold edge", "zero-area face", "split normals",
    "overlapping UVs", "inverted face", "duplicate vertex", "loose edge",
)
_CLEARED = ("missing UV map", "unassigned material", "negative scale")


def _sample(rng, meshes, issues, number):
    codes = rng.sample(range(len(meshes) * len(issues)), number)
    return [(meshes[c // len(issues)], issues[c % len(issues)]) for c in codes]


def _warning(mesh, issue):
    return f"WARN {mesh} | {issue}".encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    meshes = [f"{assembly}/{part}" for assembly in _ASSEMBLIES for part in _PARTS]
    old = max(2, terms // 4)
    checklist = _sample(rng, meshes, _WARNINGS, terms - old)
    recurring = dict(zip(rng.sample(range(count), 2), checklist[:2]))
    checklist.extend(_sample(rng, meshes, _CLEARED, old))
    rng.shuffle(checklist)
    words = tuple(_warning(mesh, issue) for mesh, issue in checklist)

    files = []
    revision = rng.randint(100, 999)
    for export in range(count):
        level = rng.randrange(4)
        header = f"Loader kit r{revision} | export {export:04d} | LOD {level}\n"
        log = bytearray(header, "ascii")
        for node in range(1, length // 32 + 2):
            if node == 1 and export in recurring:
                mesh, issue = recurring[export]
            else:
                mesh = rng.choice(meshes)
                issue = rng.choice(_WARNINGS) if rng.randrange(48) == 0 else None
            faces = rng.randint(24, 4800 >> level)
            line = f"MESH {mesh} | node {node:04d} | triangles {faces}\n"
            log.extend(line.encode("ascii"))
            if issue:
                log.extend(_warning(mesh, issue))
                log.extend(f" | node {node:04d}\n".encode("ascii"))
            if len(log) >= length:
                break
        files.append(bytes(log[:length]))
    return tuple(files), words
