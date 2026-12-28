# Reusing a filtered byte column as a lookup key

An indexed image stores one palette code per pixel. Suppose code 0 means transparent and an exporter needs separate red, green and blue streams for the visible pixels. A staged implementation saves the visible codes and reads them back for each color channel. Some palettes let the exporter use a required color stream as the lookup key.

Consider a palette where the green value is 255 minus the code. Input codes 0, 33, 255, 33 produce green values 222, 0, 222. Each green value identifies its original code, so two lookup tables can recover red and blue from the green stream. Filtering applies only to the original codes. Deleting zero again would lose a visible pixel.

## When reuse is exact

The input is a byte string. A fixed rule decides which codes survive. Each output column has a 256-entry table mapping a surviving code to one byte. Return immutable columns in the requested order. Preserve input order and duplicates in each. The rule and tables must be independent of position and neighboring rows.

A column can serve as a key if any two allowed codes with the same key byte agree in every output column. This functional dependency permits some collisions. A text index can fold uppercase and lowercase letters together if the other fields describe the folded character. A field recording the original case would break the dependency.

Count distinct values in each column across all allowed codes and choose a column with the largest count. If any key exists, its count equals the number of distinct output rows. No column can have more values than that. Testing one such column therefore suffices, even in a tie.

Choose one representative code per key byte. Compose that mapping with each remaining table and verify that every allowed code reproduces its original outputs. If verification fails, filter the source codes once and use the resulting stream for all lookups. Checking the entire domain makes the plan safe for later batches with different code frequencies.

## Accounting for setup

The demonstration in `experiment.py` counts the lengths of streams consumed and returned by byte operations. A returned stream counts even when it shares storage with the input. These totals exclude allocator behavior, internal buffers and lookup metadata.

In the sprite sample, 4,096 of 16,384 pixels survived. All methods returned 12,288 bytes. Filtering each color separately accounted for 61,440 logical bytes. Staging the surviving codes took 45,056. Using green as the key took 36,864, saving the write and one read of the 4,096-byte intermediate. Preparation added 3,321 logical bytes and examined 510 values for distinct counts.

With k columns, the plan retains up to k − 1 replacement tables of 256 bytes each. The plan stores no batch data. Rebuild the plan if the filter or mappings change. Here, successful discovery costs at least 512 logical bytes per column. A single batch can save at most twice its input length over staging, so the one-shot path skips discovery for inputs of at most 256 bytes per column.

If every code survives, a key saves no stream traffic over separate passes. Without a key, staging can cost extra. In a test with one invalid status byte among 16,384, staging three independent fields took 131,065 logical bytes against 98,301 for separate passes, before 2,688 bytes of unsuccessful discovery.

## Different filters

The programs in `trial.py` also consider narrower filters. A broader output can supply a narrower one if it retains every needed code and its bytes determine both inclusion and value. The search chooses the shortest eligible stream.

One program reports the excess for readings at or above each alarm threshold. Another exports local palette indices by layer and color channels by material. A third sends print programs to production lines and commands to finishing stations. The adverse catalog reuses program numbers for orders that require different finishing decisions.
