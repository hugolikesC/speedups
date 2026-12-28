"""Reuse ordered byte outputs as inputs for more selective projections."""

from random import Random

_CODES = bytes(range(256))


def label():
    return ("Sensor alarm histories with excess above each limit",
            "Indexed graphics layers with RGB streams by material",
            "Print line programs and optional finishing station commands",
            "Print jobs sharing program numbers but requiring different finishing")


def _fields(spec):
    """Yield sorted source codes and the corresponding emitted bytes."""
    kind, *params = spec
    if kind == "alarms":
        for threshold in params[0]:
            yield _CODES[threshold:], _CODES[:256 - threshold]
    elif kind == "graphics":
        layers, materials, layer, material, local, rgb = params
        for group in range(layers):
            codes = bytes(x for x in _CODES if layer[x] == group)
            yield codes, codes.translate(local)
            for tag in range(materials):
                part = bytes(x for x in codes if material[x] == tag)
                for channel in rgb:
                    yield part, part.translate(channel)
    elif kind == "print":
        lines, line, program, stations = params
        for group in range(lines):
            codes = bytes(x for x in _CODES if line[x] == group)
            yield codes, codes.translate(program)
            for station in stations:
                active = bytes(x for x in codes if station[x] != 255)
                yield active, active.translate(station)
    else:
        raise ValueError("unknown job")


def direct(payload):
    data, spec = payload
    return tuple(data.translate(bytes.maketrans(src, dst), _CODES.translate(None, src))
                 for src, dst in _fields(spec))


def _groups(spec):
    groups = {}
    size = 0
    for codes, values in _fields(spec):
        groups.setdefault(codes, []).append((size, values))
        size += 1
    return groups, [b""] * size


def _emit(data, keys, fields, outputs):
    drop = _CODES.translate(None, keys)
    if len(fields) > 1 and drop:
        data = data.translate(None, drop)
        drop = b""
    for index, values in fields:
        outputs[index] = data.translate(bytes.maketrans(keys, values), drop)


def _shared(data, groups, outputs):
    # Even a unique field benefits when most source codes are irrelevant.
    unused = _CODES.translate(None, b"".join(groups))
    if unused and len(groups) > 1:
        data = data.translate(None, unused)
    for src, fields in groups.items():
        if src:
            _emit(data, src, fields, outputs)
    return tuple(outputs)


def strong(payload):
    data, spec = payload
    return _shared(data, *_groups(spec))


def _factor(src, fields, table, emitted):
    # Is every required child decision a function of the parent's output?
    keys = src.translate(table)
    if len(emitted.translate(None, keys)) != len(emitted) - len(src):
        return None  # A retained and a rejected code have the same parent byte.
    if len(set(keys)) < len(keys):
        for _, values in fields:
            if keys.translate(bytes.maketrans(keys, values)) != values:
                return None  # Two retained codes need different child values.
    return keys


def optimized(payload):
    data, spec = payload
    groups, outputs = _groups(spec)
    if len(data) <= 1024 or len(groups) < 3:
        return _shared(data, groups, outputs)
    return _reuse(data, groups, outputs, _emit)


def _reuse(data, groups, outputs, emit):
    groups.pop(b"", None)
    if not groups:
        return tuple(outputs)
    order = sorted(groups, key=len, reverse=True)
    smallest = len(order[-1])
    parents = []
    for src in order:
        fields = groups[src]
        source, keys = data, src
        domain = frozenset(src)
        for scope, stream, table, emitted in reversed(parents):
            if len(stream) >= len(source) or not domain < scope:
                continue
            candidate = _factor(src, fields, table, emitted)
            if candidate is not None:
                source, keys = stream, candidate
                if not source:
                    break
        if source:
            emit(source, keys, fields, outputs)
        if len(src) > smallest:
            for index, values in fields:
                parents.append((domain, outputs[index], bytes.maketrans(src, values), values))
    return tuple(outputs)


def nested_raw(payload):
    """Extra control isolating nested filtering from reuse of output bytes."""
    data, spec = payload
    groups, outputs = _groups(spec)
    order = sorted(groups, key=len, reverse=True)
    scopes = {src: frozenset(src) for src in order}
    parent = {}
    for i, src in enumerate(order):
        parent[src] = next((p for p in reversed(order[:i])
                            if scopes[src] < scopes[p]), None)
    needed = set(parent.values())
    streams = {None: data}
    for src in order:
        source = streams[parent[src]]
        fields = groups[src]
        if src in needed:
            ids = source.translate(None, _CODES.translate(None, src))
            streams[src] = ids
            for index, values in fields:
                outputs[index] = ids.translate(bytes.maketrans(src, values))
        else:
            _emit(source, src, fields, outputs)
    return tuple(outputs)


def cases(seed):
    random = Random(seed).random

    def draws(n, cap):
        return bytes(int(random() * cap) for _ in range(n))

    # Background noise mixed with occasional excursions of varying magnitude.
    levels = tuple(range(10 + int(random() * 5), 231, 7 + int(random() * 3)))
    samples = bytes(int(10 + 245 * random() ** 7) for _ in range(49152))

    # Each layer has its own local palette and material assignments.
    layers, materials = 4, 8
    offset = int(random() * 256)
    layer = bytes((x + offset) % layers for x in _CODES)
    material = bytes(((x + offset) // layers) % materials for x in _CODES)
    local = bytes(((x + offset) % 256) // layers for x in _CODES)
    palette = tuple(draws(256, 256) for _ in range(3))
    graphics = ("graphics", layers, materials, layer, material, local, palette)

    def catalog(programs):
        # Two order codes per template, e.g. different package quantities.
        lines = 4
        line = bytes((x // 2 + offset) % lines for x in _CODES)
        program = bytes((x // (2 * lines) + offset) % programs for x in _CODES)
        commands = []
        for _ in range(12):
            command = bytes(int(random() * 80) if random() < 0.35 else 255
                            for _ in range(128))
            commands.append(bytes(command[x // 2] for x in _CODES))
        return ("print", lines, line, program, tuple(commands))

    return {
        "first": (samples, ("alarms", levels)),
        "second": (draws(49152, 256), graphics),
        "third": (draws(49152, 256), catalog(32)),
        "adverse": (draws(8192, 256), catalog(3)),
    }
