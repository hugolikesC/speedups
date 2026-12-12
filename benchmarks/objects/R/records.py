"""Object metadata from a synthetic material preview scene."""
from random import Random


_SHAPES = ("box", "sphere", "cylinder", "cone", "capsule", "torus")


def _primitive(rng, shape, size):
    """Return the modeling parameters and local half-extents in millimetres."""
    if shape == "box":
        y, z = rng.randrange(25, 90), rng.randrange(35, 105)
        return {"width_mm": 2 * size, "depth_mm": 2 * y, "height_mm": 2 * z}, (size, y, z)
    if shape == "sphere":
        return {"radius_mm": size}, (size, size, size)
    if shape == "torus":
        tube = rng.randrange(5, 20)
        return {"major_mm": size, "tube_mm": tube}, (size + tube, size + tube, tube)
    if shape == "capsule":
        half = rng.randrange(10, 42)
        return {"radius_mm": size, "barrel_mm": 2 * half}, (size, size, size + half)
    half = rng.randrange(30, 105)
    key = "base_radius_mm" if shape == "cone" else "radius_mm"
    return {key: size, "height_mm": 2 * half}, (size, size, half)


def _placement(rng, shelf, column, extents):
    # Quarter turns about X and then Z only permute the half-extents.
    rx, ry, rz = extents
    tilt, spin = rng.choice((0, 90)), 90 * rng.randrange(4)
    if tilt:
        ry, rz = rz, ry
    if spin in (90, 270):
        rx, ry = ry, rx
    x = (2 * column - 11) * 160 + rng.randrange(-12, 13)
    y = (11 - 2 * shelf) * 160 + rng.randrange(-12, 13)
    z = shelf * 20 + rz
    return {
        "x_mm": x, "y_mm": y, "z_mm": z, "tilt_deg": tilt, "spin_deg": spin,
        "min_x_mm": x - rx, "min_y_mm": y - ry, "min_z_mm": z - rz,
        "max_x_mm": x + rx, "max_y_mm": y + ry, "max_z_mm": z + rz,
    }


def _finish(rng):
    material = rng.choice((None, "Satin", "Grès", "青磁", "Porcelain", "Émail bleu", "Walnut"))
    status = "unassigned" if material is None else rng.choice(("draft", "review", "approved"))
    properties = {
        "material": material,
        "status": status,
        "visible": rng.randrange(10) != 0,
        "locked": status == "approved",
    }
    if material is not None:
        properties["roughness_pct"] = rng.randrange(5, 96)
        properties["coat_µm"] = rng.randrange(10, 180)
    if status == "review":
        properties["note"] = rng.choice(('Compare with swatch "B"', "Check rim\nReduce gloss",
                                         r"Inspect layer Finish\Highlight", "🔍 Check lower edge"))
    return properties


def cases(seed: int):
    rng = Random(seed)
    sizes = {}
    for shape in _SHAPES:
        choices = list(range(24, 84))
        rng.shuffle(choices)
        sizes[shape] = choices

    scene = []
    for shelf in range(12):
        slots = [(shape, source) for shape in _SHAPES for source in ("editor", "library")]
        rng.shuffle(slots)
        for column, (shape, source) in enumerate(slots):
            geometry, extents = _primitive(rng, shape, sizes[shape].pop())
            transform = _placement(rng, shelf, column, extents)
            finish = _finish(rng)
            header = {
                "name": f"{shape}-{len(scene) + 1:03d}",
                "shape": shape, "source": source, "shelf": shelf + 1,
            }
            # The editor exports modeling fields first. Library assets carry
            # finish metadata before their placement and modeling fields.
            if source == "editor":
                record = {**header, **geometry, **transform, **finish}
            else:
                record = {**header, **finish, **transform, **geometry}
            scene.append(record)
    return {"material-preview-scene": scene}
