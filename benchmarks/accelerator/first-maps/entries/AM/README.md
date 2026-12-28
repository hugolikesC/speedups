# Search keys for sound effect clips

A sound editor searches a project browser by words, while imported clip labels use mixed case, underscores and hyphens. The index stores a lowercase ASCII key for each label. Each underscore or hyphen becomes one space. Adjacent spaces stay separate, and digits and other punctuation keep their positions. For example, `P0001_Paper-Rustle_Close_R001-T01` becomes `p0001 paper rustle close r001 t01`.

The input consists of printable ASCII byte strings. Each synthetic label identifies a project, effect, microphone, reel and take. The seed supplies the project number and varies the effect and microphone choices. There are 64 takes per reel. The reel and take numbers together distinguish all 8,192 possible positions within one project. Search keys are for matching, so multiple original spellings may intentionally share a key.

## One batch

`convert` lowercases a label and replaces the two separators. Each change affects a single byte independently. With at least eight keys to convert, `fast` builds one translation table inside the call and passes it to the built-in byte translator for every key. Smaller groups use the direct conversion.

Timeline clips can recur. For batches of at least 64 labels, the first 16 guide a decision about grouping. A constant prefix prompts an exact whole-batch count before repeating one answer. With at most four distinct prefix labels, a dictionary groups the complete input by exact label. The results are then looked up at every original position. A varied prefix skips grouping. The prefix never determines the output.

The sample can miss repeats later in a batch or suggest grouping just before a long run of distinct labels. Hashing, extra dictionaries and table construction can cost more than direct conversion. The table rule assumes ASCII and independent one-byte replacements. It would need to change for Unicode case folding or collapsing runs of punctuation.
