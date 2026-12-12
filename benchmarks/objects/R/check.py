"""Check geometry, field order, scalar types and compact UTF-8 output."""
from hashlib import sha256
from itertools import product
import json
import random

from records import cases


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def signature(row):
    return tuple((k, type(v), v) for k, v in row.items())


def wire(row):
    require(type(row) is dict and 1 <= len(row) <= 400, "record")
    for key, value in row.items():
        require(type(key) is str and len(key) <= 4096, "key")
        if type(value) is str:
            require(len(value) <= 4096, "text length")
        elif type(value) is int:
            require(-(1 << 63) <= value < 1 << 63, "integer range")
        else:
            require(type(value) is bool or value is None, "scalar")
    # Strict UTF-8 encoding with ensure_ascii=False also rejects surrogates.
    encoded = json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    require(signature(json.loads(encoded)) == signature(row), "round trip or order")
    return encoded


def geometry(row, index):
    shape = row["shape"]
    if shape == "box":
        dimensions = ("width_mm", "depth_mm", "height_mm")
        spans = tuple(row[k] for k in dimensions)
    elif shape == "sphere":
        dimensions = ("radius_mm",)
        spans = (2 * row["radius_mm"],) * 3
    elif shape == "torus":
        dimensions = ("major_mm", "tube_mm")
        r, t = row["major_mm"], row["tube_mm"]
        require(r > t, "self-intersecting ring")
        spans = (2 * (r + t), 2 * (r + t), 2 * t)
    else:
        radius = "base_radius_mm" if shape == "cone" else "radius_mm"
        length = "barrel_mm" if shape == "capsule" else "height_mm"
        dimensions = (radius, length)
        diameter = 2 * row[radius]
        spans = (diameter, diameter, row[length] + (diameter if shape == "capsule" else 0))
    require(all(type(row[k]) is int and row[k] > 0 for k in dimensions), "dimensions")
    require(all(n % 2 == 0 for n in spans), "fractional half-extent")
    require(row["tilt_deg"] in (0, 90) and row["spin_deg"] in (0, 90, 180, 270), "angles")

    # Transform all eight corners instead of directly permuting the extents.
    corners = []
    for x, y, z in product(*[(-n // 2, n // 2) for n in spans]):
        if row["tilt_deg"] == 90:
            y, z = -z, y
        for _ in range(row["spin_deg"] // 90):
            x, y = -y, x
        corners.append((x + row["x_mm"], y + row["y_mm"], z + row["z_mm"]))
    for axis, values in zip("xyz", zip(*corners)):
        require((min(values), max(values)) == (row[f"min_{axis}_mm"], row[f"max_{axis}_mm"]),
                ("bounds", index, axis))
    shelf, column = divmod(index, 12)
    require(type(row["shelf"]) is int and row["shelf"] == shelf + 1
            and row["min_z_mm"] == shelf * 20, "support")
    left, bottom = 320 * (column - 6), 320 * (5 - shelf)
    require(left < row["min_x_mm"] < row["max_x_mm"] < left + 320, "horizontal cell")
    require(bottom < row["min_y_mm"] < row["max_y_mm"] < bottom + 320, "vertical cell")
    return dimensions


def validate(rows):
    require(type(rows) is list and len(rows) == 144, "scene size")
    require(len({id(row) for row in rows}) == len(rows), "shared dictionary")
    head = ("name", "shape", "source", "shelf")
    placement = ("x_mm", "y_mm", "z_mm", "tilt_deg", "spin_deg",
                 "min_x_mm", "min_y_mm", "min_z_mm", "max_x_mm", "max_y_mm", "max_z_mm")
    shapes = ("box", "sphere", "cylinder", "cone", "capsule", "torus")
    seen = set()
    digest = sha256()
    fields = volume = key_changes = reordered = moved = changed = common = 0
    for i, row in enumerate(rows):
        encoded = wire(row)
        digest.update(encoded)
        fields += len(row)
        volume += len(encoded)
        require(row["shape"] in shapes and row["name"] == f"{row['shape']}-{i+1:03d}", "identity")
        require(all(type(row[k]) is int for k in placement), "coordinates")
        dims = geometry(row, i)
        seen.add((row["shape"], tuple(row[k] for k in dims)))
        surface = ("material", "status", "visible", "locked")
        require(type(row["visible"]) is bool and type(row["locked"]) is bool, "flags")
        require(row["locked"] == (row["status"] == "approved"), "approval")
        if row["material"] is None:
            require(row["status"] == "unassigned", "unassigned material")
        else:
            require(type(row["material"]) is str and
                    row["status"] in ("draft", "review", "approved"), "status")
            surface += ("roughness_pct", "coat_µm")
            require(type(row["roughness_pct"]) is int and 0 <= row["roughness_pct"] <= 100
                    and type(row["coat_µm"]) is int and row["coat_µm"] > 0, "surface")
            if row["status"] == "review":
                require(type(row["note"]) is str, "annotation")
                surface += ("note",)
        order = dims + placement + surface if row["source"] == "editor" else surface + placement + dims
        require(tuple(row) == head + order, ("key order", i))
        if i:
            prev = rows[i - 1]
            shared = row.keys() & prev.keys()
            common += len(shared)
            changed += sum(type(row[k]) is not type(prev[k]) or row[k] != prev[k] for k in shared)
            key_changes += row.keys() != prev.keys()
            reordered += row.keys() == prev.keys() and tuple(row) != tuple(prev)
            moved += [k for k in prev if k in row] != [k for k in row if k in prev]
    for i in range(0, len(rows), 12):
        actual = {(r["shape"], r["source"]) for r in rows[i:i + 12]}
        require(actual == set(product(shapes, ("editor", "library"))), "shelf mix")
    require(len(seen) == len(rows), "repeated primitive dimensions")
    require(1500 <= fields <= 40000 and volume < 4 * 1024**2, "volume")
    require(key_changes and reordered and changed > common // 2, "insufficient variation")
    print(f"{fields} fields, {volume} bytes, {key_changes} key-set changes, "
          f"{moved} shared-key reorderings ({reordered} with the same key set), "
          f"{changed}/{common} shared values changed")
    print("UTF-8 SHA-256", digest.hexdigest())


def main():
    before = random.getstate()
    for seed in (1, 2):
        data = cases(seed)
        require(type(data) is dict and list(data) == ["material-preview-scene"], "case")
        rows = data["material-preview-scene"]
        print(f"Seed {seed}  ", end="")
        validate(rows)
        again = cases(seed)["material-preview-scene"]
        require(set(map(id, rows)).isdisjoint(map(id, again)), "shared across calls")
        require(list(map(signature, rows)) == list(map(signature, again)), "determinism")
    require(random.getstate() == before, "global random state changed")
    print("All checks passed")


if __name__ == "__main__":
    main()
