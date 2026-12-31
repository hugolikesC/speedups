"""Constant-operation dispatch totals for the five-day mailroom schedule."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    letters, sheets, packets, contents, sent, pages = state
    mon, tue, wed, thu, fri = schedule
    # Each day supplies internal letters and pages, then packets and contents.
    ml, ms, mp, mc = mon[0][-1], mon[1][-1], mon[2][-1], mon[3][-1]
    if ticks == 1:
        return ml, ms, packets + mp, contents + mc, sent + letters, pages + sheets

    # By Tuesday every opening item has left, with one sheet per packet.
    sent += letters + packets
    pages += sheets + contents + packets
    weeks, tail = divmod(ticks, 5)
    tl, ts, tp, tc = tue[0][-1], tue[1][-1], tue[2][-1], tue[3][-1]
    wl, ws, wp, wc = wed[0][-1], wed[1][-1], wed[2][-1], wed[3][-1]
    hl, hs, hp, hc = thu[0][-1], thu[1][-1], thu[2][-1], thu[3][-1]
    if weeks:
        fl, fs, fp, fc = fri[0][-1], fri[1][-1], fri[2][-1], fri[3][-1]
        registered = mp + tp + wp + hp + fp
        sent += weeks * (ml + tl + wl + hl + fl + registered)
        pages += weeks * (ms + ts + ws + hs + fs + mc + tc + wc + hc + fc + registered)
        # Correct the provisional totals for Friday arrivals still waiting.
        if tail == 0:
            return fl, fs, fp, fc, sent - fl - fp, pages - fs - fc - fp
        if tail == 1:
            return ml, ms, fp + mp, fc + mc, sent - fp, pages - fc - fp

    # Tuesday clears both Monday trays. All later packets wait until Friday.
    sent += ml + mp
    pages += ms + mc + mp
    if tail == 2:
        return tl, ts, tp, tc, sent, pages
    if tail == 3:
        return wl, ws, tp + wp, tc + wc, sent + tl, pages + ts
    return hl, hs, tp + wp + hp, tc + wc + hc, sent + tl + wl, pages + ts + ws
