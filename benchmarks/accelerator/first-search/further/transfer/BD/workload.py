"""Synthetic JavaScript reference pages for locale-aware money formatting.

A documentation editor searches shared JSDoc tags, parameter descriptions
and example calls across editions for different locales and currencies.
Each page covers a selection of helpers. The search also includes older
currencies and optional tags absent from this edition.
"""

from random import Random


LOCALES = ("en-US", "fr-CA", "de-DE", "it-IT", "en-GB", "es-ES", "nl-NL",
           "ja-JP", "pt-BR", "fi-FI", "en-AU", "da-DK", "fr-FR", "sv-SE")
CURRENCIES = ("EUR", "GBP", "USD", "CAD", "JPY", "AUD", "DKK", "BRL", "SEK", "CHF")
SCOPES = ("item", "order", "invoice", "shipment", "daily", "weekly", "monthly", "annual")
AMOUNTS = ("Price", "Tax", "Discount", "Fee", "Cost", "Credit", "Refund", "Total")


def _entry(field, helper, locale, currency):
    return (
        "/**\n"
        f" * @function {helper}\n"
        f" * @param {{number}} {field} - Amount in {currency}.\n"
        f' * @param {{string}} [locale="{locale}"]\n'
        f' * @param {{string}} [currency="{currency}"]\n'
        " * @returns {string} Localized amount with a currency symbol.\n"
        f' * @example {helper}(1234.5, "{locale}", "{currency}")\n'
        " * @see Intl.NumberFormat\n"
        " */\n\n"
    )


def generate(seed, count, length, terms):
    rng = Random(seed)
    helpers = [(s + a, "format" + s.capitalize() + a) for s in SCOPES for a in AMOUNTS]
    editions = rng.sample([(loc, cur) for loc in LOCALES for cur in CURRENCIES], count)
    files = []
    for loc, cur in editions:
        header = f"// Money formatting reference for {loc} in {cur}\n\n"
        parts = [header]
        size = len(header)
        for field, helper in rng.sample(helpers, len(helpers)):
            entry = _entry(field, helper, loc, cur)
            parts.append(entry)
            size += len(entry)
            if size >= length:
                break
        files.append("".join(parts)[:length].encode("ascii"))

    queries = ["@param {number}", "@returns {string}", "@deprecated", "@throws {RangeError}"]
    names = [tag + fn for _, fn in helpers for tag in ("@function ", "@example ")]
    names.extend(f"@param {{number}} {field}" for field, _ in helpers)
    descriptions = [f"@param {{number}} {field} - Amount in {cur}."
                    for field, _ in helpers for cur in CURRENCIES + ("DEM", "FRF")]
    examples = [f'@example {fn}(1234.5, "{loc}", "{cur}")'
                for loc, cur in editions for _, fn in helpers]
    queries.extend(rng.sample(names, terms // 6))
    queries.extend(rng.sample(descriptions, terms // 3))
    queries.extend(rng.sample(examples, terms - len(queries)))
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
