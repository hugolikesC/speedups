# When a changed page can share its replacement

**Verdict — a useful niche optimization.** The page index correctly avoids rebuilding unaffected immutable byte pages. Its advantage depends on which IDs change. In a spreadsheet exporter, editing one shared heading affected every sheet even though each sheet used only eight of 225 IDs. Indexing then increased total logical buffer writes from 58,791 to 60,863 bytes. Grouping equivalent layouts cut that total to **13,735 bytes**. Shuffling the same cells reversed the gain.

These are reproducible work counts. No elapsed time or physical memory traffic was measured.

## Testing the original result

I reproduced the reported comparison on the three supplied seed-1 examples, including all 72 update batches. The field and page order, byte values and retained replies matched a full reconstruction. Even when every affected page is known exactly, several pages can share the same new bytes.

| Method | Setup bytes | New output bytes on edits | Total buffer writes | Discovery positions |
| --- | ---: | ---: | ---: | ---: |
| Packed translation | 53,760 | 995,328 | 1,049,384 | 0 |
| Page masks | 58,910 | 211,840 | 271,406 | 12,288 |
| Posted offsets and writable mirrors | 115,200 | 211,840 | 341,045 | 12,288 |
| Independent page lists | 55,838 | 211,840 | 267,974 | 12,288 |
| On-demand search | 53,760 | 211,840 | 266,428 | 291,994 |
| Layout sharing | 70,204 | 211,840 | 282,340 | 12,288 |
| Screened sharing | 57,374 | 211,840 | 269,510 | 13,824 |

`lists` stores one page number per distinct ID and page, then unions page numbers per changed field. It needs neither cell offsets nor writable mirrors. The examples use 2,078 one-byte entries and read 1,856 address bytes on edits. The mask implementation copied 1,896 mask bytes and performed 2,374 mask ORs. Page lists incur array objects and set operations. Their modest byte advantage gives no timing or total memory guarantee.

`find` starts without a page scan. On the first effective change to an ID, it searches each page once and remembers matching page numbers. Its discovery count charges the logical prefix through the first match, or the entire page on a miss. It saved writes at the cost of much larger search prefixes. None of the three examples had matching layouts for the sharing extension.

## A matched transfer and a counterexample

Each synthetic worksheet is a 16 by 16 grid. It has seven sheet-specific style IDs and one common heading ID. Every raw page and initial source record is distinct. A pipeline produces height, padding and decimal precision. The low two bits of the format code determine precision, so different local formats can give the same displayed metric. Four font-size edits change only height, except in the extended 27-edit test.

The table counts setup and edits together. The original automatic policy chose indexing on these layouts. The independent `full` control matched packed translation.

| Workbook | Packed | Indexed | Lists | Share | Screen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared heading, 4 sheets | 8,027 | 8,121 | 8,059 | 3,963 | 4,027 |
| Shared heading, 16 sheets | 29,783 | 30,371 | 29,911 | 8,151 | 8,407 |
| Shared heading, 32 sheets | 58,791 | 60,863 | 59,047 | 13,735 | 14,247 |
| Local edits, 32 sheets | 58,791 | 29,119 | 27,303 | 12,711 | 13,223 |
| Shuffled bodies | 58,791 | 60,863 | 59,047 | 67,495 | 59,559 |
| Shuffle outside sample positions | 58,791 | 60,863 | 59,047 | 67,495 | 68,007 |
| Different local heights | 58,791 | 60,863 | 59,047 | 53,415 | 53,927 |
| Different local heights, 27 edits | 247,230 | 249,394 | 247,486 | 247,742 | 248,254 |

With 32 sheets, moving the edits from four sheet-specific styles to the common heading increases indexed edit output from 1,024 to 32,768 bytes. Packed translation writes 32,768 either way. For the common heading every changed lane needs every page. The extra mask cost is 900 bytes to initialize masks, 256 membership writes and 916 bytes of lookup slices. On-demand search needs only 32 initial ID visits because the heading is first everywhere. Four local edits instead require 31,812 visits.

## Sharing across different IDs

Replace IDs by their ranks in order of first use. Both `[7, 3, 7]` and `[8, 9, 8]` have pattern `[0, 1, 0]`. Retain a pattern group and the original IDs in first-use order for each page. For one changed field, project those IDs through its updated conversion table. At position `i` the output equals the projected vector at rank `pattern[i]`. Equal patterns and equal vectors therefore imply equal ordered bytes. Store one translation per such pair within this field and batch. Rebuild the temporary dictionary for the next field or batch. A later edit can split an earlier match safely.

The implementation skips projection for a lone affected page, a unique pattern or a page with no repeated ID. Dictionary matches use exact equality. The temporary dictionary has at most one entry per selected page. The persistent additions are group sizes and each participating page's group number and ordered IDs.

On 32 matching sheets, `share` performed 8,192 first-use rank lookups and built 8,192 pattern bytes and 256 ordered-ID bytes. Across setup and edits it projected 1,792 bytes, made 224 dictionary probes, inserted seven entries and translated 1,792 page bytes. All methods decoded 229 records and published 239 tuple slots for 122,880 logical snapshot bytes. The index needed 28,075 setup and 32,788 edit writes. Sharing needed 11,683 and 2,052 respectively, including 1,024 new output bytes on edits.

Against `lists`, sharing wins in logical writes when skipped page payload exceeds patterns, ordered IDs and newly produced projection bytes. Here those are 55,552 saved versus 10,240 added. Python ranking and dictionary operations may still cost more than the saved native translations.

`screen` ranks up to 16 evenly spaced positions per page before full grouping. Equal layouts must match on the sample. A singleton can be rejected safely. Candidates still need exact pattern and projection equality. Shuffling each body preserves frequencies, membership and edit fan-out while breaking layout matches. Screening avoided full grouping there. Keeping the sampled column intact defeated the screen and cost another 512 bytes.

With different local heights, two initial fields still share. The changed height field has 32 distinct projections. Every effective heading edit then adds 256 projection bytes over `lists` without saving an output page. The initial saving of 6,656 bytes disappears at 26 edits, or 24 with screening. The 27-edit run confirms both losses.

## Reproduction and limits

Run `python3 -B independent.py` with Python 3.10+ for the standalone controls. For reuse, construct `Planes(pages, sources, stages, lanes, mode="share")`, read `value()` and pass a dictionary of source replacements to `apply()`. To include the reviewed implementations and original inputs in the checks, make their `experiment.py` importable alongside `independent.py` and run the following.

```sh
python3 -B - <<'PY'
import independent
import experiment
independent.main(experiment)
PY
```

The combined run checked 1,629 complete replies across nine methods and 16 cases. It recomputes ordered results, holds old replies, recycles update dictionaries and checks changed-page counts and reuse of unchanged bytes for selective methods. Cases include all 121 words of length zero through four on three IDs under all 27 ternary assignments, a 257-page layout, empty pages, unused IDs, aliases and changes that preserve the output.

Totals charge explicit table, index, mask slice, staging, output, sample, pattern, order and vector bytes. A translation returning its input object adds no new payload. `translate_B` and `project_B` count bytes submitted even then. `key_B` counts sample, pattern and projection bytes offered as key material. Tuple slots, set operations, page-address reads, interpreter copies and allocation costs are separate from byte writes. The automatic selector can retain both sampled endpoint sets while building a third set for an interior page.

This combines familiar dictionary encoding, inverted lists and sharing of immutable values. It requires a fixed layout of at most 256 distinct byte IDs, complete source replacements and a pure position-independent conversion. Choose compact page selection for localized edits, try sharing when templates recur, and prefer simple translation on mixed, unique pages with widespread edits. Flattening each snapshot into fresh arrays can erase the benefit.
