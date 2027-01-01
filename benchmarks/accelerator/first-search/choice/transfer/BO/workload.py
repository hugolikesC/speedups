"""Local CSV parser diagnostics for imports from several branches of a shop.

Each log covers one kind of report. Its batches rotate through branch presets,
printing the effective flags and how many rows used each feature. Presets stay
fixed within one export. Searches compare both states of selected flags, find
mentions regardless of state, or look for one setting across all presets.
"""

from random import Random


_REPORTS = ("orders", "returns", "stock", "prices", "sales", "parts", "bins", "shipments")
_BRANCHES = ("hill", "coast", "river", "park", "mill", "harbor", "lake", "grove")
_FLAGS = (
    "trim_fields", "skip_blanks", "skip_comments", "quoted_fields",
    "unescape_quotes", "allow_multiline", "strict_columns", "header_row",
    "fold_headers", "strip_bom", "decimal_comma", "group_digits",
    "infer_dates", "parse_booleans", "empty_as_null", "keep_leading_zeros",
    "expand_tabs", "normalize_spaces", "warn_duplicates", "track_offsets",
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    reports = list(_REPORTS)
    branches = list(_BRANCHES)
    rng.shuffle(reports)
    rng.shuffle(branches)
    run = rng.randrange(100000, 900000)
    settings = {}
    keys = []
    files = []
    for page in range(count):
        start, index = divmod(page, len(reports))
        report = reports[index]
        body = bytearray(f"import {run + page} report={report}\n", "ascii")
        batch = 0
        while len(body) < length:
            branch = branches[(start + batch) % len(branches)]
            prefix = f"[{report}.{branch}] flag "
            fresh = prefix not in settings
            if fresh:
                flags = list(_FLAGS)
                rng.shuffle(flags)
                settings[prefix] = [(flag, rng.getrandbits(1)) for flag in flags]
            batch += 1
            rows = rng.randint(50, 5000)
            body.extend(f"batch {batch} rows={rows}\n".encode("ascii"))
            for flag, enabled in settings[prefix]:
                if not enabled:
                    uses = 0
                elif flag in ("header_row", "fold_headers", "strip_bom"):
                    uses = rng.getrandbits(1)
                elif flag in ("strict_columns", "track_offsets"):
                    uses = rows
                else:
                    uses = rng.randint(0, rows)
                state = "on" if enabled else "off"
                body.extend(f"{prefix}{flag}={state} uses={uses}\n".encode("ascii"))
                if fresh and len(body) <= length:
                    keys.append((prefix, flag))
                if len(body) >= length:
                    break
        files.append(bytes(body[:length]))

    # Compare both settings for some keys, and broaden the other searches.
    rng.shuffle(keys)
    words = []
    for i, (prefix, flag) in enumerate(keys):
        key = prefix + flag + "="
        if i < terms // 4:
            words.extend((key + "on", key + "off"))
        elif i % 4 == 0:
            words.append("flag " + flag + rng.choice(("=on", "=off")))
        else:
            words.append(key)
        if len(words) == terms:
            break
    rng.shuffle(words)
    return tuple(files), tuple(word.encode("ascii") for word in words)
