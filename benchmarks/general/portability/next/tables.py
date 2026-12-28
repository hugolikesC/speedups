"""Render both validated panels, or just one of them."""
import argparse
from collections import Counter
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t

REFS = ("Direct", "Simple")
NEW = ("Bulk", "Next", "FlatC", "Native")


def medians(row):
    def twice(samples):
        timed = sorted(samples)
        return timed[3] + timed[4]
    result = {m: twice(row["ns"][m]) for m in t.METHODS}
    result["Best"] = min(result[m] for m in REFS)
    return result


def comparison(keys, med, candidate, reference):
    wins = Counter()
    ratios = []
    times = [0, 0]
    ties = 0
    for key in keys:
        a, b = med[key][candidate], med[key][reference]
        ratios.append(b / a)
        times[0] += a
        times[1] += b
        if a < b:
            wins[key.split("/")[0]] += 1
        ties += a == b
    n = len(keys)
    won = sum(wins.values())
    gm = math.exp(math.fsum(map(math.log, ratios)) / n)
    return (f"{candidate} | {reference} | {times[0]/2e6:.4f} | {times[1]/2e6:.4f} | "
            f"{gm:.4f} | {min(ratios):.4f}–{max(ratios):.4f} | "
            f"{won}/{ties}/{n-won-ties} | {sum(v == 2 for v in wins.values())}")


def counts(keys, rows, family):
    total = sum(rows[k]["rows"] for k in keys)
    floor = sum(rows[k]["detail"]["minimum"] for k in keys)
    print(f"These {len(keys)} jobs contain {total:,} rows. The unrestricted opaque "
          f"callback floor totals {floor:,} calls ({floor/total:.1%} of rows).\n")
    print("Direct | Simple | General | Bulk | Next | FlatC | Native")
    print("---:|---:|---:|---:|---:|---:|---:")
    print(*(f"{sum(rows[k]['calls'][m] for k in keys):,}"
            for m in t.METHODS if m != "Special"), sep=" | ")
    if family == "FIND":
        miss = [k for k in keys if rows[k]["detail"]["missing_keys"]]
        print(f"\n{len(keys)-len(miss)} jobs are all-present. On the {len(miss)} jobs "
              "with a guaranteed miss, stopping with one unresolved key would visit "
              f"{sum(rows[k]['detail']['promised_stop'] for k in miss):,} rows instead of "
              f"{sum(rows[k]['rows'] for k in miss):,}. This conditional count is untimed.")
        print("Granting the stated presence and duplication promises bounds the total "
              "minimum number of projection calls between "
              f"{sum(rows[k]['detail']['conditional_lower'] for k in keys):,} and "
              f"{sum(rows[k]['detail']['conditional_upper'] for k in keys):,}.")
    else:
        print(f"\n{sum(rows[k]['detail']['unproved_rows'] for k in keys):,} rows need "
              "fields outside the first row's projection. Grouping cannot reuse those "
              "rows solely by that projection.")
    print()


def render(p, panel, manifest, records):
    entries = p.unseal(manifest)["entries"]
    print("##", "Original panel" if panel == "original" else "Fresh panel", "\n")
    present = [c for c in p.LETTERS if entries[c]["status"] == "included"]
    print(f"Enrolled {len(present)}/99. Manifest SHA-256 {manifest['sha256']}.\n")
    for code in p.LETTERS:
        item = entries[code]
        if code not in present:
            print(f"- {code} — {item['status']} {item['reason'] or ''}".rstrip())
    print()
    jobs = records[0]["jobs"]
    for data in records:
        env = data["runtime"]
        print(f"- CPython {env['python']} on {env['os']} {env['machine']}. "
              f"Extension SHA-256 {data['extension']}.")
        p.need(data["sequence"] == records[0]["sequence"], "unpaired jobs")
        for key, row in data["jobs"].items():
            for field in ("input", "output", "calls", "detail"):
                p.need(row[field] == jobs[key][field], "different inputs or work")
    print()
    for family in ("READ", "FIND"):
        for profile in p.KINDS:
            keys = [key for key in records[0]["sequence"]
                    if p.FAMILY[key.split("/")[0]] == family and key.split("/")[1] == profile]
            print(f"### {family} · {profile}\n")
            if not keys:
                print("No enrolled jobs.\n")
                continue
            counts(keys, jobs, family)
            print("Python | Method | Control | Method ms | Control ms | GM | Range | W/T/L | Won both")
            print("---|---|---|---:|---:|---:|---:|---:|---:")
            paired = []
            for data in records:
                version = data["runtime"]["python"]
                med = {k: medians(data["jobs"][k]) for k in keys}
                paired.append((version, med))
                for m in ("General", *NEW):
                    refs = ("Best", "Special") if m in ("Next", "Native") else ("Best",)
                    for ref in refs:
                        print(version, comparison(keys, med, m, ref), sep=" | ")
                print(version, comparison(keys, med, "Native", "FlatC"), sep=" | ")
            print()
            for version, med in paired:
                print(f"#### CPython {version}, medians in microseconds\n")
                print("Job | " + " | ".join(t.METHODS) + " | Best/Next | Best/Native | Native calls | Floor")
                print("---|" + "|".join(["---:"] * (len(t.METHODS) + 4)))
                for k in keys:
                    row = med[k]
                    print(k, *(f"{row[m]/2000:.4f}" for m in t.METHODS),
                          f"{row['Best']/row['Next']:.4f}", f"{row['Best']/row['Native']:.4f}",
                          jobs[k]["calls"]["Native"], jobs[k]["detail"]["minimum"], sep=" | ")
                print()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--panel", choices=("fresh", "original"))
    ap.add_argument("--records", type=Path, default=t.HERE)
    ap.add_argument("--directory", type=Path, default=t.HERE)
    args = ap.parse_args()
    p = t.prior()
    print("# Whole batches of indexed calculations and first-position lookups\n")
    print("Methods are fixed before transfer. Best takes the smaller of Direct and Simple "
          "for each job with hindsight. Ratios divide control by method, so above one "
          "favors the method. GM is the geometric mean across paired jobs. Totals sum "
          "whole-call medians including setup and synchronous release. W/T/L counts "
          "strict wins, ties and losses before rounding. Won both counts applications "
          "with a strict win at both seeds. See PLAN.md for the conditional call bounds.\n")
    for panel in ([args.panel] if args.panel else ("original", "fresh")):
        manifest = p.read(args.records / (panel + ".json"))
        records = []
        for v in ("313", "315"):
            raw = p.read(args.records / (panel + "-" + v + ".json"))
            data = t.verify(p, panel, args.directory.resolve(), manifest, raw)
            p.need(data["runtime"]["python"].startswith("3." + v[1:] + "."), "version pairing")
            records.append(data)
        render(p, panel, manifest, records)
    print("The specialist can use application knowledge outside an opaque callback. "
          "The fixed native control helps separate wrapper costs from saved work. "
          "These are synthetic programs on a particular host, with related seeds "
          "and profiles. Neither broad applicability nor independent samples follow.")


if __name__ == "__main__":
    main()
