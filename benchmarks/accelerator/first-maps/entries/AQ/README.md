# Library pull labels for bound journals

A reading list identifies individual articles. Staff need the journal code, bound volume and issue range for each request. The list keeps its original order, including repeated requests for the same article or volume.

The catalogue uses a 12-digit integer code with leading zeros understood. Six digits identify the journal, four identify the issue within that journal and two identify an article within the issue. Issue and article codes count from zero. Printed issue and volume numbers count from one. Every volume holds eight consecutive issues. For example, code 799 points to the last article slot of issue 8, while code 800 starts issue 9 in volume 2.

## Reuse within one list

The direct conversion decodes the journal and issue, finds the volume and formats all four numbers. The batch version divides each code by 800 to discard its position inside the volume. This works at journal boundaries because the million article slots per journal split evenly into 1,250 volumes. The quotient therefore identifies the whole physical volume, even across a mixture of journals.

A local dictionary stores the label for each volume encountered. A second dictionary shares the printed volume number and issue range across journals. Only the journal prefix differs for the same volume number. Each call starts empty and returns a label for every input position.

For n requests across v physical volumes, the loop performs n lookups and formats v labels. At most 1,250 different suffixes are needed. Apart from the result the dictionaries take space proportional to v. Short lists or lists with a different volume number for every article may pay for both dictionaries without much reuse. Irregular bindings or missing issue numbers would require a separate catalogue of actual volume boundaries.

## Synthetic reading lists

The generator interleaves 32 journals. Each contributes at most 256 requests with an issue stride from one to six. The largest span within one journal is 1,530 issue steps, less than the 10,000 available codes, so wrapping cannot repeat an issue. The journals have distinct codes even across the wrap at one million. The first journal and first issue together encode the seed for every nonempty list. The batch algorithm needs no information about list generation.
