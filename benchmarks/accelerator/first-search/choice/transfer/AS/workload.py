"""Search WebVTT excerpts from an invented shorebird series, The Turning Tide.

Editors look for species, sounds and shots of particular behaviour. Each reel
opens on its featured bird, then follows a small flock. The shot list includes
unfilmed species and combinations of behaviour and location that may be absent.
"""

from random import Random


_BIRDS = (
    "dunlin", "avocet", "curlew", "whimbrel", "sanderling", "redshank",
    "oystercatcher", "turnstone", "ringed plover", "grey plover", "knot",
    "little egret", "greenshank", "purple sandpiper", "bar-tailed godwit",
    "black-winged stilt", "golden plover", "Kentish plover", "spoonbill",
    "common sandpiper",
)
_ACTIONS = (
    "feeds", "stands still", "turns back", "lowers its bill", "takes off",
    "shakes its wings", "lands", "calls", "preens", "rests", "steps forward",
    "looks up",
)
_PLACES = (
    "by the tide line", "beside a pool", "near the pier", "on the spit",
    "at the water's edge", "among the shells", "on the mudflat", "near the flock",
    "in the shallows", "beside the channel", "on the sandbar", "by the rocks",
)
_CUTAWAYS = (
    "[Waves breaking]", "[Wind in the reeds]", "[Wingbeats]", "[Distant gulls]",
    "A ripple betrays the movement of a shrimp.", "Water runs into the channels.",
    "The smallest tracks are already gone.", "A shadow passes over the sand.",
)
_LEADS = ("The", "Nearby, the", "Watch as the", "Behind us, the", "Now the")


def _time(seconds):
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02}.000"


def generate(seed, count, length, terms):
    rng = Random(seed)
    birds = rng.sample(_BIRDS, len(_BIRDS))
    filmed = birds[:-5]
    files = []
    for reel in range(count):
        lead = filmed[reel % len(filmed)]
        flock = [lead] + rng.sample([b for b in filmed if b != lead], 4)
        data = bytearray(f"WEBVTT - The Turning Tide - Reel {reel + 1}\n\n", "ascii")
        start = 0
        while len(data) < length:
            if start and rng.randrange(5) == 0:
                text = rng.choice(_CUTAWAYS)
            else:
                bird = rng.choice(flock) if start else lead
                action, place = rng.choice(_ACTIONS), rng.choice(_PLACES)
                text = f"{rng.choice(_LEADS)} {bird} {action} {place}."
            cue = f"{_time(start)} --> {_time(start + 4)}\n{text}\n\n"
            data.extend(cue.encode("ascii"))
            start += 5
        files.append(bytes(data[:length]))

    # Include featured and unfilmed birds even on a short editorial checklist.
    words = birds[:2] + birds[-2:]
    short = birds[2:-2] + list(_CUTAWAYS) + list(_PLACES)
    short += [f"{bird} {action}" for bird in birds for action in _ACTIONS]
    short += [f"{action} {place}" for action in _ACTIONS for place in _PLACES]
    words.extend(rng.sample(short, min(len(short), (terms - len(words)) // 2)))

    # Draw detailed descriptions without building every possible sentence.
    combinations = len(birds) * len(_ACTIONS) * len(_PLACES)
    for index in rng.sample(range(combinations), terms - len(words)):
        pair, location = divmod(index, len(_PLACES))
        species, action = divmod(pair, len(_ACTIONS))
        words.append(f"{birds[species]} {_ACTIONS[action]} {_PLACES[location]}")
    rng.shuffle(words)
    return tuple(files), tuple(word.encode("ascii") for word in words)
