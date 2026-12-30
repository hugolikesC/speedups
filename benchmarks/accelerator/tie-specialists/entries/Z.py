"""Order conference talks by room and descending in-person demand."""

from collections import defaultdict


TITLE = "Room buckets with shared booking totals"
IDEA = (
    "Group talks by room and rank only the rooms needed for the requested prefix. "
    "Sharing totals across records with different online counts helps when bookings "
    "repeat, but other JSON layouts still require full decoding."
)
_SEPARATORS = " \t\r\n:,"


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return tuple(rows)

    rooms = defaultdict(list)
    for row in rows:
        rooms[row[0]].append(row)

    totals = {}

    def demand(row):
        # Six quotes delimit three plain field names. Any extra quote,
        # escaped name or different field order takes the general path.
        fields = row[2].split('"', 7)
        if (len(fields) != 7 or fields[1] != "confirmed"
                or fields[3] != "waitlist" or fields[5] != "online"):
            return secondary(row)
        pair = fields[2], fields[4]
        score = totals.get(pair)
        if score is None:
            try:
                confirmed = int(pair[0].strip(_SEPARATORS))
                score = -confirmed - int(pair[1].strip(_SEPARATORS))
            except ValueError:
                return secondary(row)
            totals[pair] = score
        return score

    result = []
    remaining = len(rows) if limit is None else limit
    for room in sorted(rooms):
        talks = rooms[room]
        if len(talks) > 1:
            if remaining == 1:
                result.append(min(talks, key=demand))
                break
            talks.sort(key=demand)
        if remaining < len(talks):
            result.extend(talks[:remaining])
            break
        result.extend(talks)
        remaining -= len(talks)
        if remaining == 0:
            break
    return tuple(result)
