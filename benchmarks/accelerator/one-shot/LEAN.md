# Indexing from a fresh Python process

[lean.py](lean.py) is a standalone control for the [earlier command](../vault-launch/index.py). It uses the CPython standard library on POSIX systems. The command needs no installed scanner, cached results or third-party package. Use CPython 3.11 or later for the `-P` flag.

```sh
python3 -B -S -P -X utf8 lean.py Folder "$FOLDER"
python3 -B -S -P -X utf8 lean.py Zip "$ZIP"
python3 -B -S -P -X utf8 lean.py Home "$FOLDER"
```

Use a trusted copy of the release. `FOLDER` points at the extracted Speedups Galaxy directory. `ZIP` points at the original archive. Input text must be valid UTF-8 and relative filenames must already use Unicode NFC. Folder reads ordinary Markdown files in sorted path order. Home reads only `Start Here.md`.

The scan adapts [DL's forward searches](../headings/entries/DL/candidate.py). It writes each accepted heading directly into a JSON fragment. CPython's `_json.encode_basestring` quotes filenames and titles. The command writes one complete UTF-8 array and a line feed after all inputs succeed. It keeps the serialized result in memory.

Only Zip imports the archive helpers. It maps a single-disk ZIP read-only, checks directory entries against local headers and rejects overlapping records. It reads stored or deflated Markdown members under `Speedups Galaxy/`, checking uncompressed byte lengths and CRCs. It never extracts files. Unselected payloads are skipped. Use ordinary ZIP32 archives with ASCII or flagged UTF-8 names and no encryption, data descriptors or archive comment. The reader assumes trusted sizes and does not authenticate files or impose resource limits for hostile archives.

Run `python3 -IBS check_lean.py` to check mixed compression, damaged headers, payload corruption, unsafe paths and failure without partial output. The original release also matched the previous reference command byte for byte for all three tasks on CPython 3.13.18 and 3.15.3.
