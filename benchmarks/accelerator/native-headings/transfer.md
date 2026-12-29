# Does the scanner work inside the link indexer?

A documentation checker must return an answer for every link, including repeated links to the same file. [This integration check](check_index.py) changes only the `headings` function in a private copy of the [published Indexed implementation](../real-docs/workload.py). Path resolution, the two dictionaries, result order and handling of repeated destinations stay in place. No heading lists are supplied to the method.

## Run the check

Use a trusted build and a checkout containing the original [document revision](../real-docs/PLAN.md) in its local Git database. The existing corpus reader disables network transports and lazy fetching. From this folder, use the same CPython interpreter for both commands.

```sh
BINARY_DIR=$(mktemp -d)
python3 -IBS build.py "$BINARY_DIR"
python3 -IBS check_index.py "$BINARY_DIR"
```

The check validates the earlier source registration, verifies the Markdown bytes and regenerates the links and independent line-by-line answers. It loads the extension by its exact interpreter-specific filename. The first native scan happens inside Indexed on **All**. **Unique** follows in the same process. Each call starts with empty dictionaries.

For both tasks, the check requires exact tuple types and ordered values, compares the entire result with the original Direct and Indexed methods, then reports answer counts and the SHA-256 digest of the complete serialized result. The [registered answers](../real-docs/registration.json) include the four targets with no headings.

| Task | Ordered links | Distinct targets | Returned heading rows |
| --- | --- | --- | --- |
| All | 4,224 | 1,633 | 18,036 |
| Unique | 1,633 | 1,633 | 6,732 |

The extension passed both comparisons on an Apple Silicon Mac with CPython 3.10.22, 3.13.18 and 3.15.3. It also rejected subclasses and invalid batch members after valid pages. Subsequent calls handled an empty batch, Unicode, an embedded zero, a lone surrogate, an unclosed fence and repeated headings.

No clock runs in this check. These results establish agreement on the published links and the listed examples. They do not measure how much scanner speed transfers to a checker that must also resolve paths, manage reuse and construct every answer.
