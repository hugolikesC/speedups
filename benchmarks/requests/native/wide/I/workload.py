"""Build a localized manual for the print presets of a reporting application."""

from random import Random


LANGS, PRESETS, OPTIONS = 4, 64, 16
HALF = OPTIONS // 2
# Each language has shared labels and headings, then a title and two cells
# per option for each preset. English is complete. None inherits English.
SHARED, WIDTH = OPTIONS + 2, 1 + 2 * OPTIONS
SPAN = SHARED + PRESETS * WIDTH
# Inputs and questions share the catalog prefix, then have distinct offsets.
DEFAULT = ROW = LANGS * SPAN
EXPANDED = DEFAULT + PRESETS * OPTIONS
TABLE = ROW + LANGS * PRESETS * OPTIONS
PAGE = TABLE + LANGS * PRESETS * 2
COUNT = PAGE + LANGS * PRESETS


def _title(page):
    language, preset = divmod(page, PRESETS)
    return language * SPAN + SHARED + preset * WIDTH


def _compute(q, read, ask):
    if q < ROW:
        text = read(q)
        return ask(q % SPAN) if text is None else text
    if q < TABLE:
        row = q - ROW
        page, option = divmod(row, OPTIONS)
        label = ask(page // PRESETS * SPAN + option)
        mm = read(DEFAULT + row % (PRESETS * OPTIONS))
        cell = _title(page) + 1 + 2 * option
        return f"| {label} | {mm} | {ask(cell)} | {ask(cell + 1)} |\n"
    if q < PAGE:
        table = q - TABLE
        heading = ask(table // (2 * PRESETS) * SPAN + OPTIONS + table % 2)
        start = ROW + table * HALF
        return heading + "".join(ask(r) for r in range(start, start + HALF))
    page = q - PAGE
    body = f"# {ask(_title(page))}\n\n" + ask(TABLE + 2 * page)
    if read(EXPANDED + page % PRESETS):
        body += "\n" + ask(TABLE + 2 * page + 1)
    return body


# Each print profile combines a report type with a paper size.
_PAPER = ("A3", "A4", "A5", "B4", "B5", "Letter", "Legal", "Tabloid")
_REPORTS = (
    "Orders|Returns|Stock|Sales|Invoices|Payments|Shipments|Expenses",
    "Commandes|Retours|Stock|Ventes|Factures|Paiements|Envois|Frais",
    "Pedidos|Devoluciones|Stock|Ventas|Facturas|Pagos|Envíos|Gastos",
    "Aufträge|Retouren|Bestand|Umsatz|Rechnungen|Zahlungen|Versand|Ausgaben",
)
_LABELS = (
    "Top|Bottom|Inside|Outside|Header|Footer|Binding|Bleed|"
    "Row height|Padding|Gap|Rule|Indent|Inset|Icon|Grid",
    "Haut|Bas|Intérieur|Extérieur|En-tête|Pied|Reliure|Fond perdu|"
    "Hauteur|Marge|Écart|Filet|Retrait|Encart|Icône|Grille",
    "Arriba|Abajo|Interior|Exterior|Cabecera|Pie|Lomo|Sangrado|"
    "Altura|Margen|Espacio|Línea|Sangría|Recuadro|Icono|Cuadrícula",
    "Oben|Unten|Innen|Außen|Kopf|Fuß|Bund|Beschnitt|"
    "Zeilenhöhe|Abstand|Lücke|Linie|Einzug|Versatz|Symbol|Raster",
)
_HEADINGS = (
    ("Paper", "Table", "Setting | mm | Limit | Proof"),
    ("Papier", "Tableau", "Réglage | mm | Limite | Épreuve"),
    ("Papel", "Tabla", "Ajuste | mm | Límite | Prueba"),
    ("Papier", "Tabelle", "Option | mm | Grenze | Probe"),
)
_LIMIT = ("Up to {}", "Jusqu’à {}", "Hasta {}", "Bis {}")
_PROOF = ("Try {} mm", "Tester {} mm", "Probar {} mm", "{} mm testen")


def cases(seed: int):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    maxima = (32, 32, 28, 28, 16, 16, 12, 4, 24, 8, 12, 3, 12, 8, 20, 6)
    limits = [m - pick(m // 3 + 1) for _ in range(PRESETS) for m in maxima]
    defaults = [1 + pick(m) for m in limits]
    proofs = [pick(m + 1) for m in limits]
    expanded = [pick(2) for _ in range(PRESETS)]
    source = []
    for lang in range(LANGS):
        source.extend(_LABELS[lang].split("|"))
        paper, table, columns = _HEADINGS[lang]
        for heading in (paper, table):
            source.append(f"## {heading}\n\n| {columns} |\n|---|---:|---|---|\n")
        reports = _REPORTS[lang].split("|")
        for preset in range(PRESETS):
            report, size = divmod(preset, len(_PAPER))
            source.append(f"{reports[report]} · {_PAPER[size]}")
            base = preset * OPTIONS
            for i in range(base, base + OPTIONS):
                limit = _LIMIT[lang].format(limits[i])
                note = _PROOF[lang].format(proofs[i]) if proofs[i] else ""
                # The core paper limits have already been translated.
                missing = lang and i % OPTIONS >= HALF and pick(4) == 0
                source.append(None if missing else limit)
                source.append(None if lang and pick(4) == 0 else note)
    initial = tuple(source + defaults + expanded)

    # Four editorial passes. Each review publishes one report in eight sizes,
    # plus its index, paper comparison and individual rows for one proof.
    frames = []
    for _ in range(4):
        for chapter in sorted(range(LANGS * 8), key=lambda _: random()):
            start = chapter * 8
            proof = start + pick(8)
            edits = {}
            local = pick(2)
            for j in range(2 + pick(5)):
                page = proof if j < local else pick(PRESETS * LANGS)
                lang, preset = divmod(page, PRESETS)
                col = pick(OPTIONS)
                trial = pick(limits[preset * OPTIONS + col] + 1)
                note = _PROOF[lang].format(trial) if trial else ""
                edits[_title(page) + 2 + 2 * col] = None if lang and pick(5) == 0 else note
            if pick(2):
                i = pick(PRESETS * OPTIONS)
                edits[DEFAULT + i] = 1 + pick(limits[i])
            if pick(4) == 0:
                i = proof % PRESETS
                expanded[i] ^= 1
                edits[EXPANDED + i] = expanded[i]
            if pick(10) == 0:
                lang, col = pick(LANGS), pick(OPTIONS)
                label = _LABELS[lang].split("|")[col]
                edits[lang * SPAN + col] = label + " (mm)" if pick(2) else label
            pages = range(start, start + 8)
            requests = tuple(PAGE + p for p in pages) + tuple(_title(p) for p in pages)
            requests += tuple(TABLE + p * 2 for p in pages)
            requests += tuple(ROW + proof * OPTIONS + j for j in range(OPTIONS))
            frames.append((edits, requests))
    return {"print-manual": (initial, COUNT, _compute, frames)}


class _Manual:
    def __init__(self, initial):
        self.raw = list(initial)
        # Resolve text once. Only the composite slots use None for a cache miss.
        self.out = [initial[q % SPAN] if s is None else s
                    for q, s in enumerate(initial[:ROW])]
        self.out.extend([None] * (COUNT - ROW))

    def _drop_row(self, row):
        out = self.out
        out[ROW + row] = out[TABLE + row // HALF] = None
        page, col = divmod(row, OPTIONS)
        if col < HALF or self.raw[EXPANDED + page % PRESETS]:
            out[PAGE + page] = None

    def _text(self, q, text):
        out = self.out
        if out[q] == text:
            return
        out[q] = text
        lang, pos = divmod(q, SPAN)
        first = lang * PRESETS
        if pos < SHARED:
            # A shared label changes one row in each preset of this language.
            stop = first + PRESETS
            empty = [None] * PRESETS
            if pos < OPTIONS:
                out[ROW + first * OPTIONS + pos:ROW + stop * OPTIONS:OPTIONS] = empty
                side = pos // HALF
            else:
                side = pos - OPTIONS
            out[TABLE + 2 * first + side:TABLE + 2 * stop:2] = empty
            out[PAGE + first:PAGE + stop] = empty
        else:
            preset, field = divmod(pos - SHARED, WIDTH)
            if field:
                self._drop_row((first + preset) * OPTIONS + (field - 1) // 2)
            else:
                out[PAGE + first + preset] = None

    def _fill(self, q):
        out, raw = self.out, self.raw
        if q < PAGE:
            # Batch up to eight missing siblings in the same Markdown table.
            table = (q - ROW) // HALF if q < TABLE else q - TABLE
            page, side = divmod(table, 2)
            lang, preset = divmod(page, PRESETS)
            start = ROW + table * HALF
            labels = lang * SPAN
            defaults = DEFAULT + preset * OPTIONS
            cells = labels + SHARED + preset * WIDTH + 1
            for k in range(HALF):
                if out[start + k] is None:
                    col = side * HALF + k
                    label = out[labels + col]
                    mm = raw[defaults + col]
                    cell = cells + col * 2
                    out[start + k] = f"| {label} | {mm} | {out[cell]} | {out[cell + 1]} |\n"
            heading = out[lang * SPAN + OPTIONS + side]
            out[TABLE + table] = heading + "".join(out[start:start + HALF])
        else:
            page = q - PAGE
            first = TABLE + 2 * page
            body = "# " + out[_title(page)] + "\n\n"
            body += out[first] if out[first] is not None else self._fill(first)
            if raw[EXPANDED + page % PRESETS]:
                body += "\n"
                body += out[first + 1] if out[first + 1] is not None else self._fill(first + 1)
            out[q] = body
        return out[q]

    def apply(self, edits, requests):
        raw, out = self.raw, self.out
        for i, value in edits.items():
            if raw[i] == value:
                continue
            raw[i] = value
            if i < SPAN:
                self._text(i, value)
                for peer in range(i + SPAN, ROW, SPAN):
                    if raw[peer] is None:
                        self._text(peer, value)
            elif i < ROW:
                self._text(i, raw[i % SPAN] if value is None else value)
            elif i < EXPANDED:
                for row in range(i - DEFAULT, TABLE - ROW, PRESETS * OPTIONS):
                    self._drop_row(row)
            else:
                for p in range(i - EXPANDED, COUNT - PAGE, PRESETS):
                    out[PAGE + p] = None
        return tuple(out[q] if out[q] is not None else self._fill(q) for q in requests)


def special(initial, count, compute):
    return _Manual(initial)
