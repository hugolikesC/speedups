"""Two invented edit journals for a photo preview and an icon atlas."""
from random import Random


def preview(request, read):
    """Composite an 8 by 8 tile in unsigned grayscale sample space."""
    if not request.startswith("proof/"):
        return None
    tile = request[6:]
    source = read("source/" + tile)
    if type(source) is not bytes or len(source) != 64:
        return None
    opacity = read("opacity")
    if type(opacity) is not int or not 1 <= opacity <= 255:
        return source
    mask = read("mask/" + tile)
    if type(mask) is not bytes or len(mask) != 64 or not any(mask):
        return source
    layer = read("layer/" + tile)
    if type(layer) is not bytes or len(layer) != 64:
        return source
    return bytes(a + ((b - a) * m * opacity + 32512) // 65025
                 for a, b, m in zip(source, layer, mask))


def _dab(masks, x, y, erase=False):
    """Write whole mask tiles touched by a feathered circular brush."""
    changes = {}
    for ty in range(max(0, (y-10)//8), min(5, (y+10)//8+1)):
        for tx in range(max(0, (x-10)//8), min(8, (x+10)//8+1)):
            tile = f"{tx},{ty}"
            data = bytearray(masks.get(tile, bytes(64)))
            for i, old in enumerate(data):
                dx = 8*tx + i%8 - x
                dy = 8*ty + i//8 - y
                amount = max(0, min(255, (100 - dx*dx - dy*dy)*255//64))
                data[i] = min(old, 255-amount) if erase else max(old, amount)
            if any(data):
                masks[tile] = bytes(data)
            else:
                masks.pop(tile, None)
            changes["mask/" + tile] = masks.get(tile)
    return changes


def _painting(rng):
    initial = {"opacity": 180}
    for ty in range(5):
        for tx in range(8):
            tile = f"{tx},{ty}"
            raw = bytes(18 + 2*(8*tx+x) + 8*ty+y + rng.randrange(24)
                        for y in range(8) for x in range(8))
            initial["source/" + tile] = raw
            initial["layer/" + tile] = bytes(min(255, 8 + v*6//5) for v in raw)

    def view(left, width=6):
        return [f"proof/{x},{y}" for y in range(5) for x in range(left, left+width)]

    masks = {}
    frames = [({}, view(0))]
    for step in range(14):
        x = 5 + 4*step
        y = 14 + min(step, 13-step) + rng.randrange(-1, 2)
        frames.append((_dab(masks, x, y), view(min(2, step//5))))

    # Compare the original, refine a hidden tile, then restore the effect.
    frames.append(({"opacity": 0}, view(2)))
    source = initial["source/4,2"]
    frames.append(({"layer/4,2": bytes(v*3//4 for v in source)}, []))
    frames.append(({"opacity": 180}, view(2)))
    for step in range(8):
        frames.append((_dab(masks, 54-5*step, 11, erase=True), view(2-step//3)))
    for alpha in (128, 220, 255):
        frames.append(({"opacity": alpha}, view(0, 8)))
    return initial, frames


def placement(request, read):
    """Return the integer pixel rectangle of a sprite in an ordered shelf pack."""
    if not request.startswith("box/"):
        return None
    wanted = request[4:]
    order = read("order")
    width = read("width")
    gap = read("gap")
    if type(order) is not str or type(width) is not int or not 1 <= width <= 4096:
        return None
    if type(gap) is not int or not 0 <= gap <= 255:
        return None
    x = y = height = 0
    for name in order.split():
        size = read("size/" + name)
        if type(size) is int and 1 <= size <= 255:
            w = h = size
        elif type(size) is bytes and len(size) == 2:
            w, h = size
        else:
            continue
        if not w or not h or w > width:
            continue
        if x and x + w > width:
            y += height + gap
            x = height = 0
        if name == wanted:
            return f"{x},{y},{w},{h}"
        x += w + gap
        height = max(height, h)
    return None


def _atlas(rng):
    names = [f"icon{i}" for i in range(28)]
    order = names.copy()
    rng.shuffle(order)
    initial = {"width": 240, "gap": 2, "order": " ".join(order)}
    for name in order:
        w = rng.randrange(16, 65)
        initial["size/" + name] = w if rng.randrange(3) else bytes((w, rng.randrange(20, 57)))

    def boxes():
        return ["box/" + name for name in names]

    frames = [({}, boxes())]
    for width in (224, 208, 192, 176, 160, 176, 192, 208, 224, 240):
        frames.append(({"width": width}, boxes()))
    for _ in range(4):
        selected = order.pop(rng.randrange(10, len(order)))
        order.insert(rng.randrange(6), selected)
        frames.append(({"order": " ".join(order)}, boxes() + ["box/" + selected]))
    # Replace one asset and change the gutter while keeping its place in the order.
    asset = "size/" + order[5]
    frames.append(({asset: None}, boxes()))
    frames.append(({asset: 32}, boxes()))
    frames.append(({asset: bytes((32, 32))}, boxes()))
    frames.append(({asset: bytes((48, 24)), "gap": 4}, boxes()))
    frames.append(({"gap": 4}, boxes()))
    return initial, frames


def cases(seed):
    rng = Random(seed)
    yield "l-mask-preview", preview, *_painting(rng)
    yield "l-icon-atlas", placement, *_atlas(rng)
