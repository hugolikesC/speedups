# Walking tour subtitles

`records.cases(seed)["walking-tour-subtitles"]` returns a list of flat dictionaries representing the visible cells of a subtitle editor. The script is an invented walking tour with 12 stops and four cues per stop. Its tracks are English, French, Japanese and Arabic.

## Editing session

A screen normally shows eight cues. The editor advances by four cues after each review, leaving a four-cue window at the end. Each stop contributes nine snapshots.

1. Open the timeline, then group the same cells by track. These first two dictionaries compare equal in Python, yet their required JSON bytes differ because insertion order changed.
2. Clear one subtitle, then replace its two lines with one.
3. Open production notes, retime the selected cue, add a note and mark it reviewed.
4. Hide the notes, return to timeline order and resume playback. The selection becomes null.

The first seven fields hold the title, track folder, playhead, selection, playback flag and two spelling counts. Each cue adds times, captions and a review flag. Notes add one optional field per cue. Neighbouring windows share 28 cue fields.

## Unicode and output

The spelling inspector counts `Café` with a precomposed final letter separately from `Cafe\u0301` with a combining accent. Both spellings occur in keys and in the captions themselves. Other details include Arabic direction isolates, Japanese headings, joined emoji, quotation marks, backslashes and mixed line endings. Pasted production notes retain form feeds, unit separators and Unicode line separators.

The required output is compact UTF-8 JSON in insertion order, without normalization, sorting or a trailing line feed. The generator models screen exports only. The cue timings and review sequence are synthetic.

## Reproduction

Run with Python 3.10 or newer and the standard library.

```sh
python3 -B -bb check.py
```

The checks verify field order, exact scalar types after decoding, raw UTF-8, control escaping, timeline continuity and edit history. Each seed produces 108 records with 35–71 fields apiece and 6,828 fields in total. The SHA-256 input is the sequence of JSON records, each preceded by its byte length as four big-endian bytes.

| Seed | JSON bytes | SHA-256 |
| --- | ---: | --- |
| 1 | 403,895 | `033e5c6ae61eb1b024c399e4458dada396be3d63974e9b09f305c1635cf02473` |
| 2 | 403,300 | `1cec37c65275ab6ed269fbc7bb676c445a5536593c7669c2cf8dff627a77140a` |
