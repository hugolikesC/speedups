"""Read the published stages and dual studies without importing repository code.

Usage: python3 -IBS teams.py REPO OUT_JSON
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

BASE = Path("benchmarks/accelerator")
CODES = tuple((chr(64 + n // 26) if n >= 26 else "") + chr(65 + n % 26) for n in range(99))
BUILDS = {"313": "3.13.18", "315": "3.15.3"}
CONTROLS = ("Direct", "Keys", "Author")
METHODS = CONTROLS + ("Portable", "Bundled")
SHAPES = {"Shared": "Collapsed", "Unique": "Unique", "All": "All"}
LOCKS = {
    "stages": "ed4bcad5e510e676a470a8f1bec8df39496e8c883cc105f088b2062c99f23f4e",
    "dual": "2e3ba8b8fb67ca67c3e3bae4cd6621a49eeb1b2ad795aa4f1306f6f04ea6f5d2",
}
EVIDENCE = {
    "py313": "c29a03f2bde67bdba384e14656cdfca25562ab0fb2b187a99828414b28a12948",
    "py315": "d7b5ec36963d1bbf7be4c6401a5970d0b5490b1bf1a437f28dff16069e3bda81",
    "selection": "00ad14e90aa28a38e487e0b5877938f59c5eaeae9a38ac2d6d68305de9f5ae0f",
    "confirm313": "34676fd54dea241b6635f10fbd9e25e9322ae31d7a967573b289f3905037aac9",
    "confirm315": "d9aa24b2c29dfc7749883908664a58a2905116324c5d04658af4b0a4f00b97c0",
}
DOCS = {
    "stages": "f93359b6fd13f6d9d92b93a32a7a441e256f589fdd5e9f481f685e5eabeb0b5a",
    "dual": "fdac1e459e6fa293ae3feaf8cb75318c5a5683e35c2794612d7c67468c351237",
}

# Editorial examples from each registered application's prepare and finish functions.
# Bound to the exact application and documentation snapshots checked below.
SHARING = dict(line.split(" ", 1) for line in """\
A File lengths in the same one-MiB block use one resume offset. Five full blocks give 5,242,880 bytes.
B Different parts cut to the same length in millimetres share the conversion to feet and sixteenths of an inch.
C Banner orders with the same four-digit length share the rounded feet and fractional inches.
D Different micrometre readings with the same whole centimetres share the imperial label rounded down to an eighth of an inch.
E Different rolls marked 2.54 cm can both print 25.4 mm and one inch.
F Pieces on different jobs with matching width and height share both fractional-inch conversions.
G Files fitting in the same number of 256 KiB blocks share the reservation display in MiB.
H Matching carton specifications share a calculation of outside volume in litres and weight in kilograms.
I Different bins with identical internal dimensions share the volume and three fractional-inch conversions.
J Individual roll serials disappear before the catalogue number becomes a product description.
K Cartons with the same product ID share the six-digit design number and edition letter.
L Tickets for the same catalogue number share the craft card description and pack specification.
M A roll serial changes without changing the product code used to calculate stock size and liner length.
N Rolls with different tickets but the same product name and size share the formatted metric label.
O Different routing codes can lead to one label with stock name, sheet dimensions and pack size.
P Cartons with the same nine-digit ribbon code share both 40-column rows of the printed label.
Q Different serials with the same title share the left edge in printer dots needed to center it.
R Separate print jobs for one product share the shelf heading and price per hundred sheets.
S Pixels with the same Morton prefix share the coordinate decoding and atlas page and cell lookup.
T Points inside one 100 m square share the extent derived from the leading digits of both coordinates.
U Different plan points in one section share the conversion to column letters and a one-based row.
V Marked pixels with the same section path share the decoding of alternating horizontal and vertical decisions.
W Markers in the same hexagonal section share the polygon vertices written to the SVG.
X Segments bearing the same four-digit section label share the conversion from upward rows to top-down atlas positions.
Y Different pieces cut from one profile share the clear opening and material area calculation.
Z Nearby markers with the same quadtree prefix open one SVG preview window.
AA Two section IDs for one rectangle share the count of touched 256 by 256 pixel tiles.
AB Volumes that round up to the same centilitre share the band calculation after adding the 25 cL insert.
AC Distinct consignments with the same zone, carton code and weight share the half-kilogram band label.
AD Tickets with the same quantity of 15 g kits share the split into cartons and the resulting shipping weight.
AE Different volumes within one half-litre band share the dimensional weight printed to a tenth of a kilogram.
AF Parcels with the same packing profile share the carton choice and comparison of volume and scale weights.
AG Parcel numbers can differ while the carton and mass still select one handling lane and shipping band.
AH Different dispatch numbers can yield one scale row for the half-kilogram or manual routing decision.
AI Orders with the same packing specification share the carton fit test and routing decision.
AJ Separate manifest lines with one rate request share the comparison of scale and volume weights.
AK Different pixel addresses with the same RGB channels share a single terminal palette lookup.
AL Different swatch names can point to the same color, so the RGB to BGR channel swap happens once.
AM A vector fill and stroke with the same color can share all three linear-light conversions.
AN Repeated fills with the same six hexadecimal digits share the three channel conversions to packed linear RGB.
AO Different tiles with the same RGB suffix share the weighted grayscale calculation.
AP Uppercase and lowercase spellings normalize to the same color before the nearest palette search.
AQ Separate palette slots with one RGBA value share the blend over white and six-digit RGB rendering.
AR Different pixel edits with the same paint share the nearest point in the six-level RGB palette.
AS Paths with the same fill and background share alpha blending and the nearest palette name.
AT Job starts in the same workday beginning at 06:00 UTC share a date and ISO week label.
AU Orders on the same local date share the calendar lookup that rolls weekend orders into the upcoming workweek.
AV Equipment orders seconds apart on one UTC day share its conversion to ISO week and year.
AW Different times on one date lead to the same review weekday after that half of the month closes.
AX Local start times on the same date share the calculation of Monday and the weekly heading.
AY Work orders with one date prefix share its conversion to an ISO week label.
AZ Different ticket numbers for one booking share the weekday, dispatch week and local time window.
BA Matching release date, opening schedule and duration share the calculation of a job's completion week.
BB Orders on one scheduled local date share the ISO week year, even across the calendar-year boundary.
BC Cues on different layers at one millisecond share their zero-based frame at 25 frames per second.
BD Programme pages for the same performance date share the season and chronological sort key.
BE Video markers with the same frame number share its split into hours, minutes, seconds and frames.
BF Separate observations at one panel coordinate share the calculation of its physical LED strip position.
BG Different subjects pointing to the same journal, volume, issue and page share a sortable page label.
BH Slide variants assigned to one cue share the conversion from local show time to UTC ordering.
BI Annotations on one sheet share the padded heading that sorts in sheet-number order.
BJ Different clips in one broadcast slot share the conversion to a sortable calendar label.
BK Tickets ending in the same bin location share the walking direction and shelf order calculation.
BL Distinct art listings can share the breadcrumb for one subject, print size and paper finish.
BM Different photographs in one category directory share a single image browser label.
BN Stock numbers with a common category code share the frame profile, finish and size description.
BO Listings with one supplier category share the fractional opening dimensions of a window mat.
BP Different pack sizes under the same category share the title-cased tile heading.
BQ Stock variants with identical category fields share the four-level print catalogue breadcrumb.
BR Different product numbers with one category tag share a public catalogue URL path.
BS Listings under one category share the wall art breadcrumb and print dimensions in centimetres.
BT Different product codes on the same supplier path share the normalized metric width and height.
BU Different annotation pixels on one sheet share the column letters and one-based row.
BV Points on a brush stroke in one tile share its twelve-step quadtree path.
BW Distinct pixels in one canvas cell share the three-digit row and column label.
BX Different pixels in one tile share its spreadsheet label and horizontal and vertical extents.
BY Different local pixel offsets in one cell share the bit interleaving that yields its Morton number.
BZ Samples in one tile share the conversion from numeric column and padded row to a spreadsheet reference.
CA Two anchors at different offsets in one cell share the conversion from R1C1 coordinates to an A1 label.
CB Pixel selections with one tile address share the sixteen-level quadtree path.
CC Marks on one tile share the conversion from southwest-origin coordinates to the spreadsheet checklist cell.
CD Images of equal displayed width share the count of 256-pixel tile columns, including a partial last column.
CE A quarter-turned 1920 by 1080 image and an upright 1080 by 1920 image share one resolution badge.
CF Images with equal oriented dimensions share the sum of aligned row storage across all zoom levels.
CG Different media with the same displayed size share a centered placement in a 320 by 180 cell.
CH Video assets with matching angle, raster and pixel aspect share one centered preview rectangle.
CI Different image numbers with the same size and rotation share their displayed dimensions and gallery layout class.
CJ Different media IDs with the same geometry share the centered size and offsets in a 320 by 180 cell.
CK Different filenames with the same proof ticket share the printed dimensions after rotation.
CL Scans with matching dimensions and orientation share the tile grid and first tile index at every zoom level.
CM Changed pixels on the same reading-order page share the position on its folded sheet.
CN Different text boxes at one vertical offset share the test for a header, body or footer position.
CO Marks on one page share the calculation of folded section, sheet, face and panel.
CP Separate layout objects on one page share the press inspection label derived from its manifest key.
CQ Different pages with the same grid and gaps share the count of thumbnail slots across and down.
CR Sections with the same layout share the calculation of column widths and complete line boxes.
CS Section covers with the same size share the search for a sheet layout that can rotate individual rows.
CT Text frames of the same usable height share the count of full ten-point lines.
CU Index links with different source numbers can share the same manual heading and page range.
""".splitlines())

# Condensed from the 99 proposal READMEs. Each slot's title and link come from that README.
STRATEGIES = dict(line.split(" ", 1) for line in """\
A Reuse adjacent matches immediately. A return to an older sampled intermediate starts a larger index of completed positions.
B An input dictionary can skip both callbacks. A change in the prepared key starts a 64-key table that can grow after separated hits.
C Skip indexing under 24 items. Otherwise check eight real requests, using the last key for immediate repeats and positions for older answers.
D Keep the latest intermediate and one sample with their answers. A separated return to the sample seeds a dictionary with both entries.
E Keep the most recent intermediate handy for runs. For longer gaps, three dictionaries map integer, text and byte keys to output positions.
F Prepare every item and serve consecutive repeats from the last answer. A separated hit starts indexing in groups sized by the observed gap.
G Start with one key and answer. Once an older key returns, check the dictionary first until a new key makes the last answer the first choice again.
H Index exact inputs by answer position. For prepared values, keep the latest and a checkpoint, adding a second index only when the checkpoint returns.
I Observe up to 16 prepared values while producing answers. Multiple hits expand the window to 64, while no hits trigger a direct stretch.
J Check both tables on the first 4 to 24 positions of each block of up to 1,024. A hit keeps that particular table active for the block.
K Keep type-specific indexes at both stages. Each raw dictionary admits 128 entries per type and each intermediate dictionary admits 1,024.
L Choose input reuse if the first eight inputs have one eligible type and at most four values. Shift to prepared values if input matches dry up.
M Each stage keeps its first 4,095 distinct eligible keys and tests the most recent eligible miss separately before hashing.
N Give each stage eight actual visits to find a hit. Blocks grow from 24 to an odd maximum of 97 so checks vary their alignment with even periods.
O Cache answers by intermediate type. A run of 16 misses starts a direct interval of 32 positions, with longer intervals if misses persist.
P Create two position indexes for batches of at least 16. Drop the input index after 16 fresh inputs while retaining intermediate reuse.
Q Test up to 32 inputs for repeats. A uniform eligible block can group raw keys in insertion order and scatter results back to each position.
R Reuse the current dictionary method across runs of one type. If neither stage finds a hit, direct stretches double from 64 to 512 positions.
S Record the first output position of each eligible intermediate. After a block without hits, switch to direct mapping for 64 positions and double the gap on successive misses.
T Double indexed stretches up to 256 positions when at least one in 32 saves a call. Sparse hits lead to a direct stretch starting at 128.
U Always prepare the inputs. For batches of at least 32, check a power-of-two window near the square root of the batch size, capped at 128.
V Check every prepared value in the initial 64-position window. After a window without hits, check adjacent pairs in later windows for a return of repeats.
W Start with up to 16 indexed items and grow to 256 when at least one in eight hits. Keep the dictionary across direct gaps of up to 255 items.
X Search a prefix of roughly twice the square root of the job size. Retain the first repeating type's position index or map the remainder directly if no key repeats.
Y Keep the active dictionary method across runs of one intermediate type. An earlier stored position yields a finished answer without inspecting it.
Z Use a single setdefault operation to distinguish the current position from a completed one. This permits every result value, including unhashable objects.
AA A run of misses stops indexing after roughly twice the square root of the batch size, capped at 256. A long remaining span allows a second chance at the midpoint.
AB On jobs of at least 32 positions, test both types of reuse while answering the start of each window and select them independently.
AC After 24 real positions, keep each lookup that scored at least two hits active for up to 168 more. If both fall short, use nested maps.
AD Start jobs of at least 64 items with 16 positions using both lookups. Two hits keep a stage active as productive windows grow to 512.
AE Test both dictionaries on the first 16 positions of a block. With at least two hits, use the better-performing dictionary alone for the rest.
AF Observe up to 16 real positions at a time and keep the last type that hit at each stage. Long jobs reserve a check near the tail for late repeats.
AG If a block starts without hits, use nested maps for its remainder. Double the following block up to 2,048 positions to reduce checks on fresh data.
AH Map fewer than 64 items directly. For longer jobs, a window of up to 32 real answers counts reuse separately by stage and exact key type.
AI Start with 16 positions using both dictionaries. After each unsuccessful check, double the direct gap from 32 up to 512 positions.
AJ Test both lookups on the first 24 positions of an interval. Keep a lookup if at least a quarter of requests reaching it were hits.
AK Sample at most 16 inputs to find repeated requests. When the first 20 positions of a window produce 16 misses, process the remainder directly.
AL Sample adjacent and spaced inputs without calling either function. Choose one reuse point per independent block of up to 1,024 items.
AM Size the first window by the square root of remaining work, between eight and 128 items. Double productive windows up to 512.
AN Verify a proposed input period against every remaining position before replaying its answers. Otherwise choose an input or prepared-value dictionary.
AO Recheck input repetition in each block of up to 1,024 requests. After 24 consecutive misses, process up to 192 more without indexing.
AP Sample the first four and four spaced positions to cover input gaps from one through 16. Check intermediate values only as they arrive.
AQ Use prefix and spaced samples to spot repeated inputs. A square-root miss budget capped at 256 limits the search for reusable conversions.
AR Sample a prefix and spaced positions for repeated inputs on each page. Choose prepared-value reuse separately after grouping.
AS Try both dictionaries on about a sixteenth of each block, with at least eight positions if available. Renew both tables every 4,096 positions.
AT Use the first eight positions in each group to enable each stage separately. Sustained reuse needs at least one hit per eight visits.
AU Work in groups of up to 256 positions. Check for a repeated group or repeated raw inputs before deciding how much second-stage work can be shared.
AV Grow groups to 128 when one in eight positions reuses an answer. Stop indexing inputs when only prepared values repeat often enough.
AW Revisit input cycles and intermediate sharing in groups of up to 1,024. For longer groups, sample both ends and every eighth interior position.
AX Test both lookups on the first 16 positions of every group. Keep each one only if it supplies a hit, so later groups can discover new repetition.
AY Check up to 16 evenly spaced raw values. Use separate typed dictionaries for intermediate answers, clearing them together when capacity runs out.
AZ Store completed output positions under input and intermediate keys. Use separate exact-type dictionaries to avoid mixing text, bytes and integers.
BA Sample the ends and interior of each group. Check that all raw input types match before grouping repeated keys and restoring the original order.
BB Try both dictionaries on up to eight positions per group. Alternate group lengths of 256 and 257 after the initial ramp to vary the sampling phase.
BC Pick one reuse point. Give prepared keys roughly the square root of the batch size to find a hit, with at least eight positions, then release an unused table.
BD Start with four positions plus an eighth of the batch, capped at 128. Compare input hits with additional prepared hits and keep at most one index.
BE Check intermediate reuse over a square-root window capped at 256. Longer jobs can try again at the midpoint if the first check ended early.
BF Verify a possible period from the first return of the initial item. Replaying the period requires a match at every remaining position.
BG Prepare every item and index output positions in short windows. A hit doubles the next window up to 256, while misses lead to direct work.
BH Use the first eligible intermediate type for a position dictionary. Add an input table only after a prepared hit also reveals matching raw values.
BI Keep only the first pair on short blocks. On larger blocks test both indexes across the first eighth, at least 32 items if available, and retain only those that supplied answers.
BJ Save just the first answer for up to eight items. On larger blocks, sample a square-root prefix for input grouping and switch to direct finishing if prepared values stay distinct.
BK Skip raw indexing. Check up to 16 prepared values, then double the next window when at least one in eight positions saves a call.
BL Index only prepared values. The first collision creates a second array for displaced entries, which move to the front on a hit.
BM Use two direct-mapped tables. A prepared hit also fills the matching input slot when input reuse is active and the key is eligible.
BN Give each stage a slot for its latest eligible key and a dictionary for older repeats. Both point to the same output list.
BO Predict the distance to a previous match, starting at one. After a miss, use hash bits to suggest an alternative and verify it before learning a new distance.
BP Keep the latest verified hit separate from each direct-mapped table. It remains available without hashing even if another key takes its slot.
BQ Sample the first and last 16 inputs to choose the repeating type for a raw table. Start a separate table on the first eligible intermediate.
BR Use an input slot containing only a position, since the tuple already holds the raw key. Store exact types and keys separately for prepared results.
BS Use an odd number of slots, each with a front and spare entry. A spare hit moves forward and a miss pushes the old front entry back.
BT Low hash bits select one of at most 1,024 slots at each stage. Verify exact type and equality before using the answer in the parallel result list.
BU Record the first output position under each eligible input and intermediate type. A hit can copy that result before either callback or just before finishing.
BV Prepare every item but limit the intermediate keys admitted to the position dictionaries. For example, integers wider than 8,192 bits bypass the index.
BW Give each stage one dictionary for a single exact type. A fresh check can clear that index and admit a different type when the stream changes.
BX Sample a short prefix and evenly spaced inputs for repeats of the first item's type. A match enables an input index pointing into completed answers.
BY Recheck both tables after 16 real requests. If only intermediates hit, pause input checks for up to 63 requests. Keep both tables for the final 16.
BZ Grow the dictionary with more hits, favoring the input dictionary on ties. Long jobs with no early matches get another check a quarter of the way through.
CA Look for repeats of the first item's exact type in the first eight and up to 16 spaced inputs. Only a match enables that input dictionary.
CB Give each stage separate integer, string and bytes dictionaries. Record the current output position on insertion and reuse any earlier position immediately.
CC In blocks longer than 32, require a repeated eligible key in a sample of both ends and every sixteenth interior item to enable input reuse.
CD Check about the square root of each block's positions. If neither stage hits, long blocks use direct mapping to the midpoint and then check again.
CE Start with a prefix near twice the square root of the block length. Discard each stage's position table independently if it stops finding repeats.
CF Begin with eight to 64 real positions indexed by input and by intermediate. Choose one lookup for further reuse or continue directly when neither helps.
CG Start by indexing 32 positions. After a block without reuse, check adjacent pairs and use the distance to a match to extend observation at that stage.
CH Try both indexes at the start of each window. Each needs two hits to stay enabled, so a quiet prefix in one window does not rule out later reuse.
CI Size the prefix by the square root of twice the batch length, capped at 192. This bounds setup while letting larger batches check more possible pairs.
CJ Use both tables for the first eight positions. Count actual calls saved at each stage to decide which lookups should continue.
CK Verify every item before repeating one answer for a constant eligible batch. Otherwise build two position dictionaries during the first eight requests.
CL Start with a square-root window capped at 128. At least two hits and a rate of one in 16 allow growth, with each stage judged separately.
CM Sample a uniform prefix to detect raw repetition. Verify the whole block has one eligible type before grouping first occurrences in insertion order.
CN Use typed dictionaries of first output positions for intermediate values only. Clear the three tables together at capacity while preserving the bound lookup method.
CO Start with 16 prepared values. A hit rate of one in 16 doubles the next window up to 512, while sparse hits return it to 16 and increase spacing.
CP Sample a prefix, regularly spaced pairs and the final position. Choose spacing near the square root of the block length to detect repeated inputs.
CQ Group uniform inputs only when this saves at least a quarter of preparation calls. A later block fully covered by the previous table can reuse its answers.
CR Prepare lazily and keep the current type's dictionary method ready. Each prepared key records or retrieves the first position in a single lookup.
CS Sample adjacent pairs at spaced positions. A repeated value in a uniform eligible sample triggers a full input type check before grouping.
CT Start fresh in each block of up to 4,096 positions. Group first occurrences only if every input has one eligible type and grouping removes at least an eighth.
CU Evaluate up to 32 real positions with both caches. Select input reuse at one hit per eight positions, or use prepared reuse if only it meets that threshold.
""".splitlines())


def need(ok, label):
    if not ok:
        raise ValueError("Evidence mismatch in " + label)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    need(path.resolve(strict=True) == path and path.is_file(), path.name)
    return path.read_bytes()


def payload(folder, stem):
    wire = json.loads(read(folder / (stem + ".json")))
    data = wire["record"]
    mark = digest(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())
    ref = LOCKS[folder.name]
    need(mark == wire["sha256"] == EVIDENCE.get(stem, mark) and data["format"] == folder.name + "-1" and
         (mark if stem == "sources" else data["source"]) == ref, folder.name + "/" + stem)
    return data, mark


def timings(row, job, names):
    need(all(row[field] == job[field] for field in ("input", "answer")) and
         len(row["order"]) == len(row["ns"]) == len(names) and set(row["order"]) == set(names)
         and all(type(t) is int and t > 0 for t in row["ns"]), "call identity, order or failure")
    return dict(zip(row["order"], row["ns"]))


def wtl(rows, method, control):
    wins = sum(row[method] < row[control] for row in rows)
    ties = sum(row[method] == row[control] for row in rows)
    return f"{wins}/{ties}/{len(rows) - wins - ties}"


def costs(rows, names):
    return {name: sum(t[name] for t in rows) for name in names}


def ratios(ns, method, controls):
    return {c: ns[c] / ns[method] for c in controls}


def table(folder):
    return {tuple(line.strip("| ").split(" | ")) for line in
            read(folder / "RESULTS.md").decode("utf8").splitlines() if line.startswith("| ")}


def check_ratio(rows, ns, method, control, prefix, published):
    cells = (*prefix, str(len(rows)), str(ns[control]), str(ns[method]),
             f"{ns[control]/ns[method]:.5f}", wtl(rows, method, control))
    need(cells in published, "published comparison " + str(prefix))


def stages(folder, reg, teams):
    published = table(folder)
    for build, version in BUILDS.items():
        rec, _ = payload(folder, "py" + build)
        need(rec["runtime"]["python"] == version and set(rec["entries"]) == set(CODES), "build")
        pooled = {shape: [] for shape in SHAPES}
        for code in CODES:
            jobs, series = reg["entries"][code]["jobs"], rec["entries"][code]
            need(len(jobs) == len(series["rows"]) == 30 and series["status"] == "checked", code)
            groups = {shape: [] for shape in SHAPES}
            for job, row in zip(jobs, series["rows"]):
                repeat = {"Unique": 1, "Collapsed": 16}[job["shape"]]
                need(job["prepared"] == row["prepared"] and job["k"] * repeat == job["n"], code)
                call = timings(row, job, METHODS)
                groups["Shared" if repeat == 16 else "Unique"].append(call)
                groups["All"].append(call)
            result = teams[code]["bench"][build] = {}
            for shape, rows in groups.items():
                need(len(rows) == (30 if shape == "All" else 15), code)
                pooled[shape].extend(rows)
                ns = costs(rows, METHODS)
                result[shape] = dict(jobs=len(rows), ns=ns,
                                     **{m: ratios(ns, m, CONTROLS) for m in METHODS[3:]})
            rows, ns = groups["All"], result["All"]["ns"]
            best = sum(min(row[c] for c in CONTROLS) for row in rows)
            cells = [code, version, *reg["types"][code], *map(str, ns.values()), str(best)]
            for m in METHODS[3:]:
                cells.extend((f"{ns['Direct']/ns[m]:.5f}", wtl(rows, m, "Direct")))
            need(tuple(cells) in published, f"{code} {version} total")
        for shape, rows in pooled.items():
            ns = costs(rows, METHODS)
            pre = () if shape == "All" else (SHAPES[shape],)
            for m in METHODS[3:]:
                for c in CONTROLS:
                    check_ratio(rows, ns, m, c, (*pre, version, m, c), published)


def dual(folder, teams):
    choice, seal = payload(folder, "selection")
    finalists = choice["picks"]
    docs = {row[:9] for row in table(folder) if len(row) == 11}
    totals = {code: 0 for code in CODES}
    controls = (*CONTROLS, "Map")
    probes = []
    for build, version in BUILDS.items():
        checks, mark = payload(folder, "probes" + build)
        probes.append(mark)
        need(checks["runtime"]["python"] == version and
             checks["slots"] == dict.fromkeys(CODES, "ok"), "qualification")
        for code in CODES:
            teams[code]["probes"][build] = checks["slots"][code]
    need(probes == choice["probes"], "probes in selection")
    for stage, count, tag in (("dev", 324, None), ("confirm", 2592, seal)):
        panel, pin = payload(folder, stage + "jobs")
        jobs = panel["jobs"]
        ids = {job["app"] for job in jobs}
        need(len(ids) == (27 if stage == "dev" else 72) and panel["selection"] == tag and
             panel["probes"] == probes and panel["stage"] == stage, "panel")
        if stage == "dev":
            development = ids
        else:
            need(ids == set(CODES) - development, "held-out applications")
        candidates = CODES if stage == "dev" else finalists
        for index, (build, version) in enumerate(BUILDS.items()):
            rec, mark = payload(folder, stage + build)
            need(len(jobs) == len(rec["results"]) == count and rec["panel"] == pin and
                 rec["stage"] == stage and rec["selection"] == tag and rec["probes"] == probes and
                 rec["runtime"]["python"] == version, "dual archive " + build)
            groups = {s: [] for s in ("All", "Unique", "Pairs", "Shared", "Dense")}
            for job, row in zip(jobs, rec["results"]):
                call = timings(row, job, (*controls, *candidates))
                groups["All"].append(call)
                groups[job["shape"]].append(call)
            if stage == "dev":
                need(choice["development"][index] == mark, "development pin")
                for code, total in costs(groups["All"], CODES).items():
                    totals[code] += total
                continue
            for code in finalists:
                result = teams[code]["confirmation"][build] = {}
                for shape, rows in groups.items():
                    ns = costs(rows, (*controls, code))
                    for c in controls:
                        check_ratio(rows, ns, code, c, (code, version.rsplit(".", 1)[0], shape, c), docs)
                    result[shape] = dict(jobs=len(rows), ns=ns, **ratios(ns, code, controls))
    ranked = sorted(CODES, key=totals.get)
    need(totals == choice["totals"] and ranked == choice["ranking"] and
         ranked[:5] == finalists, "ranking")
    for rank, code in enumerate(ranked, 1):
        teams[code].update(rank=rank, development_ns=totals[code],
                           finalist=code in finalists, pick=rank if rank <= 5 else None,
                           application_panel="development" if code in development else "confirmation")


def assemble(repo):
    root = repo.resolve() / BASE
    st, du = root / "stages", root / "dual"
    reg, _ = payload(st, "sources")
    lock, _ = payload(du, "sources")
    review_file = read(du / "reviews.json")
    reviews = json.loads(review_file)
    need(lock["applications"] == reg["applications"] and lock["archive"] == digest(
        read(st / "sources.json")) and digest(review_file) == lock["files"]["reviews.json"],
        "application archive or review source")
    need(tuple(SHARING) == tuple(STRATEGIES) == CODES and set(reviews) == set(CODES), "coverage")
    teams = {}
    docs = {}
    for folder in (st, du):
        docs[folder] = {c: read(folder / "entries" / c / "README.md") for c in CODES}
        need(digest(b"".join(docs[folder].values())) == DOCS[folder.name], folder.name + " docs")
    for i, code in enumerate(CODES):
        app, candidate = st / "entries" / code, du / "entries" / code
        paths = dict(application=app / "application.py", application_doc=app / "README.md",
                     candidate=candidate / "candidate.py", strategy_doc=candidate / "README.md")
        entry, rev = reg["entries"][code], reviews[code]
        src = read(paths["application"])
        need(entry["status"] == "ok" and digest(src) == reg["applications"][code] and
             digest(read(paths["candidate"])) == lock["candidates"][code] == rev["source_sha256"]
             and rev["reviewer"] == CODES[(i-37) % 99] and rev["status"] == "pass" and
             not rev["concern"], "source or review " + code)
        raw, inter = reg["types"][code]
        teams[code] = dict(
            number=i+1, title=entry["label"], purpose=ast.get_docstring(ast.parse(src)).splitlines()[0],
            sharing=SHARING[code], raw=raw, intermediate=inter, output=entry["output"],
            strategy_title=docs[du][code].decode().splitlines()[0].lstrip("# "),
            strategy=STRATEGIES[code], review={k: v.replace(" * ", " × ") for k, v in rev.items() if k != "source_sha256"},
            paths={k: p.relative_to(repo.resolve()).as_posix() for k, p in paths.items()},
            bench={}, probes={}, confirmation={})
    stages(st, reg, teams)
    dual(du, teams)
    notes = dict(
        slots="Letters identify slots within each study. A matching letter establishes neither common authorship nor a link between the two measured implementations.",
        ratios="Divide summed control nanoseconds by summed method nanoseconds on matched calls. Above one favors the method. Longer and more expensive jobs can dominate.",
        bench="Each application has distinct raw records. Shared means 16 uses of each intermediate, called Collapsed in stages. Unique means one use. Each shape has five seeds at 16, 256 and 4,096 records per build.",
        methods="Portable and Bundled are the 0.21.0 two-stage APIs. Direct composes two maps. Keys indexes prepared values within the call. Author runs the application's own optimized implementation.",
        dual="Development rank sums candidate times across 27 applications and both builds. Five finalists continued on 72 different applications. Map is the portable 0.21.0 control. Dual uses 1, 2, 6 and 24 occurrences for Unique, Pairs, Shared and Dense.",
        review="The named reviewer slot assessed the dual candidate. The review's proposed test may differ from the checks actually run.",
        environment="CPython 3.13.18 and 3.15.3 on one arm64 Mac. The first call includes per-job setup and complete ordered results. Imports, startup, caller data generation and answer checks are outside the clock.")
    return dict(notes=notes, teams=teams)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: teams.py REPO OUT_JSON")
    result = assemble(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf8")
