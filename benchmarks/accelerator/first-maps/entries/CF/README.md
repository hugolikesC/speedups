# Park amenity inventory labels

A park inventory export identifies each fixture by park, amenity type and a six-digit asset number. The label printer expects uppercase ASCII words separated by hyphens. For example, `Park 0312/Bike rack 000127` becomes `PARK-0312-BIKE-RACK-000127`. The operation preserves leading zeros and converts every slash and space individually.

Each synthetic batch starts at a seed-dependent park and serial. The serial increases modulo one million, so all 8192 requested tags can be distinct even if the numbers wrap around. Park and amenity choices use integer arithmetic and a fixed list.

The individual conversion uppercases the tag and replaces the two separators. Each input byte determines exactly one output byte. Neither separator changes under uppercasing, and the replacements introduce no letters. The batch path can therefore build a translation table once per call and apply it directly with the built-in byte operation.

Very short requests use the individual conversion. If every tag matches, one label suffices. For larger batches, repetitions among the first 32 tags can prompt a full check of the distinct count. When at least half the positions are duplicates, the batch path translates each distinct tag once and looks up every original position. A repetitive prefix can waste a dictionary build, while a varied prefix can hide later repetition. Table setup and hashing can cost more than the saved conversions for short labels.
