"""Find the longest streak of days when a production line met its target.

Pack the daily 0 or 1 flags into bytes and split at each missed day.
Each piece contains one byte per clear day. An explicit separator keeps
empty pieces, so even an empty schedule has a maximum length of zero.
This trades linear temporary space for a scan in the built-in byte routines.
"""


def total(days):
    streaks = bytes(days).split(b"\x00")
    return max(map(len, streaks))
