"""Synthetic compiler logs from builds of a graphics library.

Each job reports diagnostics for one component and some shared dependencies.
A maintainer searches for recurring warning families, affected symbols and
specific messages. The watch list also covers linker failures and diagnostic
wordings that these compile jobs never emit.
"""

from random import Random


COMPONENTS = (
    "axis", "canvas", "chart", "cursor", "frame", "grid", "icon", "image",
    "label", "layer", "legend", "marker", "panel", "path", "plot", "point",
    "ruler", "shape", "sprite", "tile",
)
FIELDS = (
    "color", "count", "flags", "height", "index", "margin", "offset", "scale",
    "size", "style", "value", "width",
)
WARNINGS = (
    "unused variable", "unused parameter", "shadowed declaration of",
    "implicit conversion of", "deprecated field", "uninitialized local",
)
ERRORS = ("unknown member", "conflicting types for", "invalid initializer for")
OTHER = ("multiple definition of", "undefined reference to", "incomplete type for")


def _log(rng, job, target, length):
    mode = rng.choice(("debug", "release", "profile"))
    header = f"[job {job}] {mode} build\nnote: compiling {target} and dependencies\n"
    parts = [header]
    used = len(header)
    while used < length:
        component = target if rng.randrange(4) else rng.choice(COMPONENTS)
        symbol = component + "_" + rng.choice(FIELDS)
        line = rng.randint(10, 2400)
        column = rng.randint(1, 80)
        if len(parts) > 1 and rng.randrange(12) == 0:
            severity, message = "error", rng.choice(ERRORS)
        else:
            severity, message = "warning", rng.choice(WARNINGS)
        text = f"{component}({line},{column}): {severity}: {message} '{symbol}'\n"
        parts.append(text)
        used += len(text)
    return "".join(parts)[:length].encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    targets = [rng.choice(COMPONENTS) for _ in range(count)]
    files = tuple(_log(rng, job, target, length) for job, target in enumerate(targets, 1))
    symbols = [f"{part}_{field}" for part in COMPONENTS for field in FIELDS]
    messages = WARNINGS + ERRORS + OTHER
    families = [f"{msg} '{part}_" for msg in messages for part in COMPONENTS]

    queries = [
        "warning:", f"warning: {rng.choice(WARNINGS)}", f"compiling {rng.choice(targets)}",
        "fatal error:", "linker failed",
    ]
    queries.extend(rng.sample(symbols, terms // 5))
    queries.extend(rng.sample(families, terms // 6))
    # Draw specific diagnostics without building the entire message catalogue.
    pairs = range(len(messages) * len(symbols))
    for pair in rng.sample(pairs, terms - len(queries)):
        message, symbol = divmod(pair, len(symbols))
        queries.append(f"{messages[message]} '{symbols[symbol]}'")
    rng.shuffle(queries)
    return files, tuple(query.encode("ascii") for query in queries)
