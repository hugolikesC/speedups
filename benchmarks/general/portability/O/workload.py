"""Replay a support desk's chat and callback queues, one snapshot per minute."""

from collections import deque
from random import Random


CHAT_TARGET = 3
CALLBACK_TARGET = 12


def compute(row):
    """Recommend chat starts, callback starts, borrowed agents and remaining work."""
    chats = row[1]
    calls = row[2]
    free = row[5]
    shortage = chats + calls - free
    if shortage <= 0:
        return chats, calls, 0, 0

    chat_due = CHAT_TARGET - row[3]
    call_due = CALLBACK_TARGET - row[4]
    borrowed = 0
    if chat_due <= 0 or call_due <= 0:
        borrowed = row[6]
        if borrowed >= shortage:
            return chats, calls, shortage, 0
    starts = free + borrowed
    if chat_due <= call_due:
        take = min(chats, starts)
        return take, starts - take, borrowed, shortage - borrowed
    take = min(calls, starts)
    return starts - take, take, borrowed, shortage - borrowed


def special(rows, requests):
    """Fused allocation loop for the ordinary tuple representation."""
    answers = []
    append = answers.append
    allowance = CALLBACK_TARGET - CHAT_TARGET
    for _, chats, calls, chat_age, call_age, free, reserve in rows:
        deficit = chats + calls - free
        if deficit <= 0:
            append((chats, calls, 0, 0))
            continue
        if chat_age < CHAT_TARGET and call_age < CALLBACK_TARGET:
            reserve = 0
        elif reserve >= deficit:
            append((chats, calls, deficit, 0))
            continue
        capacity = free + reserve
        if call_age > chat_age + allowance:
            live = capacity - calls if capacity > calls else 0
        else:
            live = capacity if capacity < chats else chats
        append((live, capacity - live, reserve, deficit - reserve))
    return tuple(answers)


def _day(seed, surge):
    """Simulate recorded chat-first service without borrowing any reserve staff."""
    draw = Random(seed).random
    chats, calls = deque(), deque()
    ready_at = [0] * 22
    rows = []
    for minute in range(480):
        incoming = int(5 * draw())
        due = int(3 * draw())
        reserve = int(5 * draw())
        burst = 9 + int(8 * draw())
        # Draw potential service durations for every seat. Both histories see
        # the same ordinary arrivals and capacity schedule, even after a burst.
        duration = [3 + int(6 * draw()) for _ in ready_at]
        if 78 <= minute < 112 or 193 <= minute < 225:
            incoming += 1
        if surge and (298 <= minute < 303 or 353 <= minute < 357 or 385 <= minute < 390):
            incoming += burst

        chats.extend([minute] * incoming)
        calls.extend([minute] * due)
        on_shift = 18 if 178 <= minute < 240 else 22
        free = [i for i in range(on_shift) if ready_at[i] <= minute]
        oldest_chat = minute - chats[0] if chats else 0
        oldest_call = minute - calls[0] if calls else 0
        rows.append((minute, len(chats), len(calls), oldest_chat, oldest_call,
                     len(free), reserve))
        # These departures belong to the historical policy. A recommendation
        # for this minute never changes later observations.
        for i in free:
            if chats:
                chats.popleft()
            elif calls:
                calls.popleft()
            else:
                break
            ready_at[i] = minute + duration[i]
    return tuple(rows), ()


def cases(seed):
    return {"ordinary": _day(seed, False), "adverse": _day(seed, True)}
