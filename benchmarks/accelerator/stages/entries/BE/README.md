# Sortable timecodes for video markers

A video editor imports a marker list for a 25-frame-per-second timeline. Each row starts with seven decimal ASCII digits, a comma and a marker ID. Two markers at one cut can have different IDs. The editor needs one display key per row, in the original order, so a text sort in the marker panel can put the rows in frame order.

The digits count frames from zero within a single 24-hour day. Every second contains exactly 25 frames. The range is 0 through 2,159,999. Hours, minutes, seconds and frames each occupy two digits in the display key. For example, `0093079,Note` gives frame 93,079 and the key `01:02:03:04`. Fixed field widths and identical separators make lexical order agree with numeric frame order. Sorting across days would also require a day identifier.

## Sharing work in one import

The direct calculation parses the frame number, then divides it into the four fields and formats them. The batch implementation indexes complete labels by the original seven bytes. Equal digits always denote the same frame, so a repeat skips parsing as well as formatting.

Distinct frames can also share work. Dividing by 1,500 gives a whole minute and an offset within that minute. Each minute determines one hours-and-minutes prefix. Each offset determines one seconds-and-frames suffix, regardless of the hour. For instance, frame 94,579 shares the suffix `03:04` with frame 93,079. The batch builds both tables on demand and concatenates the matching parts.

At most 1,440 prefixes and 1,500 suffixes need formatting, even for 8,192 distinct frames. The complete-label table adds one entry per distinct frame. All three tables start empty on every call. The extra lookups and allocations can cost more than direct formatting on small batches with little overlap.

## Synthetic rows and checks

The generator varies the starting frame and spacing by reel and numbers each marker separately. It cycles through k positions. The largest possible separation before wrapping is 124 times 8,191 frames, less than one day, so different positions cannot coincide after wrapping.

The checks cover the day boundaries, every minute prefix and every possible offset, plus repeated, reordered and mixed-reel batches. They also convert each checked timecode back to its numeric frame.
