"""Exact linen inventories and cumulative charges for a repeating hotel roster."""


def solve(state, schedule, ticks):
    if not ticks:
        return state

    kc, kb, ka, tc, tb, ta, bill = state
    mon, tue, wed, thu, fri, sat, sun = schedule
    weeks, last = divmod(ticks - 1, 7)
    weekday = mon[6]

    # Monday collects the opening bins once and then both weekend batches
    # together on each subsequent Monday.
    weekend_k = sat[1][7] + sun[1][7]
    weekend_t = sat[4][7] + sun[4][7]

    # Tuesday through Friday collect the preceding day's exchanges.
    tuesdays = weeks + (last >= 1)
    wednesdays = weeks + (last >= 2)
    thursdays = weeks + (last >= 3)
    fridays = weeks + (last >= 4)
    visits = weeks + 1 + tuesdays + wednesdays + thursdays + fridays
    regular_k = (kb + weeks * weekend_k + tuesdays * mon[1][7]
                 + wednesdays * tue[1][7] + thursdays * wed[1][7] + fridays * thu[1][7])
    regular_t = (tb + weeks * weekend_t + tuesdays * mon[4][7]
                 + wednesdays * tue[4][7] + thursdays * wed[4][7] + fridays * thu[4][7])
    bill += weekday[7] * visits + weekday[1] * regular_k + weekday[4] * regular_t

    saturdays = weeks + (last >= 5)
    if saturdays:
        premium = sat[6]
        bill += saturdays * (premium[7] + premium[1] * fri[1][7] + premium[4] * fri[4][7])

    # Sunday adds to Saturday's bins and leaves Friday's pickup at the laundry.
    if last == 6:
        bin_k, bin_t = weekend_k, weekend_t
        away_k, away_t = fri[1][7], fri[4][7]
    else:
        today = schedule[last]
        bin_k, bin_t = today[1][7], today[4][7]
        if last:
            prior = schedule[last - 1]
            away_k, away_t = prior[1][7], prior[4][7]
        elif weeks:
            away_k, away_t = weekend_k, weekend_t
        else:
            away_k, away_t = kb, tb

    clean_k = kc + kb + ka - bin_k - away_k
    clean_t = tc + tb + ta - bin_t - away_t
    return clean_k, bin_k, away_k, clean_t, bin_t, away_t, bill
