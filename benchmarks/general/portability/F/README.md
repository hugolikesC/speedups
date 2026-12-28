# Find the next manufacturing order for a drawing

A fabrication desk checks material requests against one snapshot of open orders. The same drawing can appear in several departments, and each department can have several lots in progress. The clerk needs the first order in dispatch order for the requested department and drawing. A lookup does not reserve a lot or remove it from the queue.

## Data

Each row contains the due shift, unique ticket number, department, drawing number and units in the lot, in that order. Dispatch order is earliest shift first, with the smaller ticket number breaking ties. The supplied row order is authoritative. The lookup returns a zero-based row position, or -1 when no order matches.

The request code joins a two-digit department to a five-digit drawing number including leading zeros. For example, department 12 and drawing 00099 give 1200099. The projection uses both fields and ignores quantities. Department numbers range from 10 to 99 and drawing numbers from 0 to 99999. All fields are integers.

## Two worksheets

The generator schedules 40 departments over 14 shifts. Each department has two to four lots for each of two standard components and six to fourteen drawings with a single open lot. Its next two drawing numbers are still in planning. Both workloads use this same dispatch book.

* **Ordinary** covers morning and afternoon material checks. Each department first checks a standard component. Eight departments repeat that check, 24 ask about a current drawing and eight ask about a planned drawing.
* **Adverse** checks a proposed production schedule for outstanding orders. All 40 departments ask about a new drawing. The second round covers 30 more new drawings and ten reorders. Frequent misses require checking the entire book in a separate forward search for each code.

## Batch baseline

The full request batch is available at once. The baseline builds a dictionary of requested codes initialized to -1. It scans the book backwards, overwriting the position on each match. The last write for a code therefore gives its earliest position. Reading the dictionary in request order preserves duplicates. Each call pays for the dictionary, a complete scan and the answer tuple. Extra storage for the dictionary scales with distinct requests. This approach can do unnecessary work if every match is near the front.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks decode requests and scan the original fields independently, including ties, cross-department matches, absent codes and repeated lots.
