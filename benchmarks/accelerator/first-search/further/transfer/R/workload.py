"""Search a layout tool's help pages while migrating document presets.

Look for short switches, overlapping option names and specific defaults.
The query also includes older names, such as --output-type, that the
current help pages have dropped. Each page covers one template and style.
"""

from random import Random


TEMPLATES = ("poster", "brochure", "booklet", "flyer", "magazine", "leaflet",
             "catalogue", "report", "journal", "manual", "zine", "newsletter")
STYLES = ("compact", "classic", "modern", "airy", "bold", "plain", "formal",
          "bright", "muted", "mono", "retro", "minimal")
PARTS = ("title", "subtitle", "header", "footer", "chapter", "heading",
         "subheading", "paragraph", "caption", "footnote", "endnote", "quote",
         "list", "label", "legend", "callout", "sidebar", "code", "link",
         "index", "summary", "table", "warning", "example")
FIELDS = (
    ("font", ("serif", "sans", "mono"), "Choose the typeface."),
    ("font-size", ("10pt", "12pt", "14pt", "18pt"), "Set the type size."),
    ("font-weight", ("normal", "bold", "light"), "Set the stroke weight."),
    ("font-style", ("normal", "italic"), "Choose the font style."),
    ("color", ("black", "navy", "gray"), "Set the text color."),
    ("background", ("white", "ivory", "none"), "Choose a background fill."),
    ("align", ("left", "center", "right"), "Align lines within the block."),
    ("line-height", ("110%", "125%", "150%"), "Set the distance between lines."),
    ("wrap", ("word", "char", "none"), "Choose how to break long lines."),
    ("indent", ("0pt", "6pt", "12pt"), "Indent the first line."),
    ("margin", ("0pt", "4pt", "8pt"), "Leave space around the block."),
    ("margin-top", ("2pt", "6pt", "10pt"), "Override the top margin."),
    ("margin-bottom", ("2pt", "4pt", "8pt"), "Override the bottom margin."),
    ("border", ("solid", "dotted", "none"), "Choose a border style."),
    ("border-width", ("1pt", "2pt", "3pt"), "Set the width of the border."),
    ("padding", ("2pt", "4pt", "6pt"), "Leave space inside the border."),
)
OLD = ("typeface", "point-size", "colour", "leading", "text-align",
       "word-wrap", "space-before", "space-after", "inset")


def generate(seed, count, length, terms):
    rng = Random(seed)
    pages = [(t, s) for t in TEMPLATES for s in STYLES]
    rng.shuffle(pages)
    files = []
    for i in range(count):
        template, style = pages[i % len(pages)]
        page = bytearray(f"folio render {template} --style={style}\n".encode())
        page.extend(b"  -h, --help             Show this page.\n"
                    b"  -o, --output           Set the output file.\n"
                    b"  -f, --output-format    Select PDF or SVG.\n"
                    b"  -p, --preview          Preview the layout.\n"
                    b"  -q, --quiet            Hide progress.\n"
                    b"  -v, --verbose          Show layout details.\n")
        for part in rng.sample(PARTS, len(PARTS)):
            page.extend(f"\n{part.title()} defaults\n".encode())
            for field, options, help_text in FIELDS:
                flag = f"--{part}-{field}={rng.choice(options)}"
                page.extend(f"  {flag:<33} {help_text}\n".encode())
            if len(page) >= length:
                break
        files.append(bytes(page[:length]).ljust(length))

    queries = ["--output", "--output-format", "--output-type", "--output-folder"]
    queries.extend(rng.sample(("-h", "-o", "-f", "-p", "-q", "-v"), 4))
    pool = []
    for part in PARTS:
        for field, options, _ in FIELDS:
            name = f"--{part}-{field}"
            pool.extend((name, name + "=", name + "=" + rng.choice(options)))
        pool.extend(f"--{part}-{old}" for old in OLD)
    queries.extend(rng.sample(pool, terms - len(queries)))
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode() for q in queries)
