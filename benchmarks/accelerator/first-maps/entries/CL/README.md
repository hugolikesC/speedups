# Tight SVG view boxes for label icons

A design tool previews monochrome icons beside type labels. Extra blank rows or columns can make the artwork look off center when scaled. The cropper supplies the tight SVG viewBox for each icon, in the same order as the input.

Each mask is exactly 64 ASCII hexadecimal digits in a bytes object. Four digits encode each of 16 rows, starting at the top. The high bit of a row is the leftmost pixel. Set bits mark ink. The result is ASCII bytes containing x, y, width and height separated by spaces. Coordinates start at zero. One pixel at the lower right yields `15 15 1 1`. A blank icon yields `0 0 0 0` for an empty preview.

## From rows to one integer

The single-icon operation decodes 16 unsigned rows. It tracks the first and last rows with ink and combines the rows with bitwise OR to find the occupied columns.

The batch operation parses the entire mask as one integer. The highest and lowest set bits identify the first and last occupied rows because each row occupies 16 consecutive bits. A bitwise AND of a positive integer and its negative isolates its lowest set bit.

To find the horizontal bounds, four shifts overlay rows separated by eight, four, two and one row respectively. OR preserves ink from either side of each overlay. All shifts are multiples of 16 bits, so the low 16 bits now indicate exactly which columns contain ink. The first and last occupied columns determine the width, including any interior gaps.

A dictionary keeps one result per distinct input. A second dictionary shares formatted text across masks with the same rectangle. Unique inputs can return the dictionary values in insertion order. Repeated inputs gather the corresponding values at every position. Both dictionaries are built inside the call and discarded afterward.

For fixed-size masks, expected work is linear in the batch length. Extra tables scale with the numbers of distinct masks and rectangles. Building and looking up those tables can cost more than they save on short batches or when very few rectangles repeat.

## Synthetic inputs and checks

Each generated icon depicts twelve bars with heights from one through twelve. The bars can form one to four equal groups separated by blank columns. The right and bottom margins keep every bar inside the canvas.

Each seed and index pair has a distinct serial number below 2 to the power 43. Twelve base-12 digits have more than that many combinations. Multiplying by a power of five modulo 12 to the power 12 permutes those combinations because five and twelve are coprime. Each digit gives a bar height after adding one. Counting ink down each nonempty column in order recovers the profile regardless of margins and gaps, so distinct serials yield distinct masks.

The checks cover two full 8192-icon sets, mixed and repeated batches, every single-pixel location, blank and full masks, and scattered pixels outside the chart family. An independent pixel expansion checks the geometry on small examples.
