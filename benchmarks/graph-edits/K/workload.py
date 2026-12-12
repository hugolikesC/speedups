"""Two synthetic build graphs with exact artifact and test-input signatures."""
from functools import partial
from hashlib import sha256
from random import Random


def _builder(count):
    nodes = []

    def add(fn, *parents):
        nodes.append((fn, parents))
        return count + len(nodes) - 1

    return nodes, add


def _digest(*parts):
    # One file, or a domain tag followed by fixed-width digests in link order.
    return sha256(b"".join(parts)).digest()


def _descriptor(source):
    fields = [line.strip() for line in source.splitlines()
              if line.strip() and not line.lstrip().startswith("#")]
    return "\n".join(sorted(fields)).encode("ascii")


def _flip(data, draw):
    patch = bytearray(data)
    patch[draw.randrange(len(data))] ^= 1 << draw.randrange(8)
    return bytes(patch)


def _package_edits(initial, draw):
    # First reformat the common contract, try a wider field, then undo it.
    review = "# review\n" + "\n".join(reversed(initial[0].splitlines()))
    frames = [{}, {0: review}, {0: review.replace("u16", "u32")}, {0: review}]
    current = list(initial)
    current[0] = review
    for revision in range(80):
        i = 3 * draw.randrange(40)
        operation = draw.choice(("format", "schema", "table", "test", "pair"))
        if operation == "format":
            lines = [s for s in current[i].splitlines() if not s.startswith("#")]
            patch = {i: f"# revision {revision}\n" + "\n".join(reversed(lines))}
        elif operation == "schema":
            old, new = ("u16", "u32") if "u16" in current[i] else ("u32", "u16")
            patch = {i: current[i].replace(old, new)}
        else:
            patch = {}
            if operation in ("table", "pair"):
                patch[i + 1] = _flip(current[i + 1], draw)
            if operation in ("test", "pair"):
                patch[i + 2] = _flip(current[i + 2], draw)
        for index, value in patch.items():
            current[index] = value
        frames.append(patch)
    return frames


def _packages(draw):
    # Eight support libraries, 24 converters, eight applications.
    data = []
    for i in range(40):
        schema = f"record=type-{i:02d}\nsize=u16\nlabel=utf8"
        data.extend((schema, draw.randbytes(128), draw.randbytes(64)))
    initial = tuple(data)
    nodes, add = _builder(len(initial))
    api, linked, tests = [], [], []
    interface = partial(_digest, b"I")
    compile_key = partial(_digest, b"O")
    link_key = partial(_digest, b"L")
    test_key = partial(_digest, b"T")
    for i in range(40):
        if i < 8:
            deps = ()
        elif i < 32:
            deps = (0, 1 + (i - 8) % 7)
        else:
            first = 8 + 3 * (i - 32)
            deps = range(first, first + 3)
        descriptor = add(_descriptor, 3 * i)
        spec = add(_digest, descriptor)
        table = add(_digest, 3 * i + 1)
        fixture = add(_digest, 3 * i + 2)
        public = add(interface, spec, *(api[d] for d in deps))
        obj = add(compile_key, public, table)
        binary = add(link_key, obj, *(linked[d] for d in deps))
        tests.append(add(test_key, binary, fixture))
        api.append(public)
        linked.append(binary)
    targets = tuple(linked[32:] + tests)
    return initial, tuple(nodes), targets, _package_edits(initial, draw)


# Metric names, regions, button labels and help text for a monthly report viewer.
_CATALOGS = (
    (("Sales", "Orders", "Returns", "Stock", "Costs"),
     ("North", "East", "South", "West"), "Open", "Figures for"),
    (("Ventes", "Commandes", "Retours", "Stock", "Coûts"),
     ("Nord", "Est", "Sud", "Ouest"), "Ouvrir", "Chiffres de"),
    (("Ventas", "Pedidos", "Devoluciones", "Existencias", "Costes"),
     ("Norte", "Este", "Sur", "Oeste"), "Abrir", "Datos de"),
    (("Umsatz", "Bestellungen", "Retouren", "Bestand", "Kosten"),
     ("Nord", "Ost", "Süd", "West"), "Öffnen", "Zahlen für"),
)


def _catalog_edits(draw):
    # Blank fields are untranslated. Coverage stays fixed through the releases.
    missing = {}
    for locale in range(1, 4):
        for col in range(3):
            missing[locale, col] = draw.sample(range(20), draw.randrange(2, 7))

    def rows(locale, month):
        metrics, regions, label, help_text = _CATALOGS[locale]
        result = {}
        for i in range(20):
            title = f"{metrics[i // 4]} · {regions[i % 4]} 2025-{month:02d}"
            fields = [title, label, f"{help_text} 2025-{month:02d}"]
            for col in range(3):
                if locale and i in missing[locale, col]:
                    fields[col] = ""
            result[20 * locale + i] = "|".join((*fields, f"ref-{month}-{i}"))
        return result

    current = {}
    for locale in range(4):
        current.update(rows(locale, 1))
    initial = tuple(current[i] for i in range(80))
    frames = [{}]
    for month in range(2, 12):
        # Regenerating source locations changes no translated strings.
        notes = {i: row.rsplit("|", 1)[0] + f"|ref-{month}-{i % 20}"
                 for i, row in current.items()}
        frames.append(notes)
        current.update(notes)
        # Help copy arrives before headings. Three language teams then import
        # their catalogs separately, in a seeded order for each release.
        source = rows(0, month)
        help_only = {i: current[i].split("|", 1)[0] + "|" + row.split("|", 1)[1]
                     for i, row in source.items()}
        frames.extend((help_only, source))
        current.update(source)
        for locale in draw.sample(range(1, 4), 3):
            translated = rows(locale, month)
            frames.append(translated)
            current.update(translated)
    return initial, frames


def _field(column, row):
    return row.split("|")[column] or None


def _resolve(base, translation):
    return base if translation is None else translation


def _resource(title, label, hint):
    return "\0".join((title, label, hint)).encode("utf-8")


def _preview(title, label):
    return f"{title}\n[{label}]".encode("utf-8")


def _reports(draw):
    initial, frames = _catalog_edits(draw)
    nodes, add = _builder(len(initial))
    selectors = tuple(partial(_field, i) for i in range(3))
    defaults, packages, previews = [], [], []
    for locale in range(4):
        builds, tests = [], []
        for i in range(20):
            fields = tuple(add(select, locale * 20 + i) for select in selectors)
            if not locale:
                defaults.append(fields)
            else:
                fields = tuple(add(_resolve, a, b) for a, b in zip(defaults[i], fields))
            builds.append(add(_digest, add(_resource, *fields)))
            tests.append(add(_digest, add(_preview, *fields[:2])))
        for i in range(0, 20, 4):
            packages.append(add(partial(_digest, b"R"), *builds[i:i+4]))
            previews.append(add(partial(_digest, b"V"), *tests[i:i+4]))
    release = add(partial(_digest, b"B"), *packages)
    suite = add(partial(_digest, b"G"), *previews)
    targets = (release, suite, *packages, *previews)
    return initial, tuple(nodes), targets, frames


def cases(seed: int) -> dict[str, tuple]:
    source = Random(seed)
    return {
        "package-links": _packages(Random(source.getrandbits(64))),
        "report-resources": _reports(Random(source.getrandbits(64))),
    }
