# Software localization reports

`stream.cases(seed)` produces two synthetic status feeds for translated software resources. Each sample is a tuple of fixed field names, full value tuples and a writer factory. Construct a writer with `writer = factory(names)` and call `writer.encode(values)` for each frame. Every result is a complete, immutable ASCII JSON array of sorted name and value pairs with a final LF.

## Catalogue build phases

Eighteen builds each report six checkpoints for 16 source modules across 12 locales. Unchanged modules stay skipped (`S`). Active jobs queue (`Q`), merge the translation catalogue (`M`), check variables (`V`) and markup (`H`), compile (`C`) and pass (`P`). A missing translation (`U`), variable mismatch (`X`) or markup error (`E`) stops the job for the rest of that build.

Each value must be **one uppercase ASCII letter**. The writer escapes the fixed keys once and leaves one position inside each pair of value quotes. The generated keys, such as `fr-FR/menu`, all have equal escaped widths. That lets a single extended bytearray slice assignment put every new letter in place. A bytes copy preserves the answer across later writes. Unequal key widths use stored offsets.

## Placeholder review

Four language packs cover 12 messages. Each message has one required variable, such as `{file}`. An omitted, renamed or incomplete variable triggers a localized HTML diagnostic. It quotes the original and translated code with HTML escaping. Each review batch introduces six issues, retries one correction and clears four issues before a repeat check.

Each value must be **a plain string or `None`**. A passing resource uses JSON null. The writer maps input fields to sorted output positions. It uses `map` and `itertools.compress` to find changed fields, quotes only revised strings, and joins the rendered rows. Clearing a field restores its null fragment. An equal tuple reuses the previous reply. Storage scales with a single report.

## Checks and limits

| Case | Seed | Fields | Frames | Changed fields across transitions | Total JSON bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Build phases | 1 | 192 | 108 | 15,054 | 394,200 |
| Build phases | 2 | 192 | 108 | 15,682 | 394,200 |
| Placeholder review | 1 | 48 | 85 | 132 | 526,541 |
| Placeholder review | 2 | 48 | 85 | 132 | 473,369 |

Byte totals include the first frame. Changes compare consecutive tuples. Both writers require a nonempty tuple of distinct plain string keys and a full value tuple of the same length matching the schema. Strings can contain up to 2,048 code points. They sort before JSON escaping. The phase writer trusts its alphabet. Placeholder checks model literal variables only.

Run with Python 3.10 or newer and its standard library.

```sh
python3 -B -bb check.py
```

Checks compare full bytes with `json.dumps` in both directions and verify the build tracks, diagnostic markup and corrections. Boundary cases include unsorted Unicode keys, control characters, surrogate escapes, 800 fields and 2,048-character strings.
