"""Inspection time in milliseconds for serials printed on archive boxes.

Zero takes extra time to distinguish from the letter O. Some boxes use
fixed-width labels, while ordinary labels have no leading zeros.
"""


def inspect_run(first, count, times):
    return sum(times[int(mark)] for box in range(first, first + count)
               for mark in str(box))


def count_first(count, times, first=0):
    return sum(times[int(mark)] for box in range(first, count + first)
               for mark in str(box))


def skip_initial(first, count, times):
    return sum(times[int(mark)] for box in range(first + 1, first + count)
               for mark in str(box))


def next_label(first, count, times):
    return sum(times[int(mark)] for box in range(first, first + count)
               for mark in str(box + 1))


def between(first, stop, times):
    return sum(times[int(mark)] for box in range(first, stop)
               for mark in str(box))


def finish_shelf(first, times):
    return sum(times[int(mark)] for box in range(first, 512)
               for mark in str(box))


def full_shelf(first, times):
    return sum(times[int(mark)] for box in range(first, 512 + first)
               for mark in str(box))


def text_keys(first, count, times):
    return sum(times[str(mark)] for box in range(first, first + count)
               for mark in str(box))


def numeric_label(first, count, times):
    return sum(times[int(mark)] for box in range(first, first + count)
               for mark in int(box))


def octal_marks(first, count, times):
    return sum(times[int(mark, 8)] for box in range(first, first + count)
               for mark in str(box))


def fixed_width(first, count, times):
    return sum(times[int(mark)] for box in range(first, first + count)
               for mark in str(box).zfill(5))


def strip_zeros(first, count, times):
    return sum(times[int(mark)] for box in range(first, first + count)
               for mark in str(box).lstrip("0"))


def cases():
    times = [43, 11, 17, 15, 16, 18, 24, 14, 26, 21]
    by_text = dict(zip("0123456789", times))
    return (
        (inspect_run, (948, 429, times[:]), {}),
        (count_first, (429, times[:]), {"first": 948}),
        (count_first, (390, times[:]), {}),
        (inspect_run, (99998, 389, times[:]), {}),
        (inspect_run, (98, 414.0, times[:]), {}),
        (skip_initial, (948, 429, times[:]), {}),
        (next_label, (948, 429, times[:]), {}),
        (between, (98, 512, times[:]), {}),
        (between, (513, 512, times[:]), {}),
        (finish_shelf, (98, times[:]), {}),
        (finish_shelf, (512, times[:]), {}),
        (full_shelf, (98, times[:]), {}),
        (text_keys, (948, 429, by_text.copy()), {}),
        (text_keys, (948, 429, times[:]), {}),
        (inspect_run, (948, 429, by_text.copy()), {}),
        (numeric_label, (98, 414, times[:]), {}),
        (numeric_label, (98, 0, times[:]), {}),
        (octal_marks, (100, 405, times[:]), {}),
        (fixed_width, (0, 390, times[:]), {}),
        (fixed_width, (9998, 389, times[:]), {}),
        (strip_zeros, (0, 390, times[:]), {}),
        (strip_zeros, (100, 401, times[:]), {}),
    )
