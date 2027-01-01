"""Dialogue notes for a game about recovering lost cargo in a chain of ports.

An editor checks paths and branch names from a quest plan against excerpts
of drafted scenes. Undrafted scenes have no files or incoming links, so
their paths miss. A branch can still match the same role and cargo at
another port.
"""

from random import Random


_PORTS = (
    "candle_quay", "reed_lock", "wind_harbour", "salt_steps", "blue_sluice",
    "hush_pier", "lantern_cut", "glass_fen", "rope_market", "thimble_bay",
)
_ROLES = (
    "pilot", "mapmaker", "diver", "lamp_keeper", "shipwright", "potter",
    "rope_maker", "courier", "boat_guard", "sail_mender",
)
_CARGO = (
    "tide_chart", "tin_whistle", "brass_key", "pearl_box", "red_sail",
    "bell_rope", "paper_kite", "fog_horn", "silver_net", "wooden_gull",
)
_FLAGS = ("low_tide", "after_dusk", "ferry_open", "has_skiff", "found_clue", "daylight")
_LEADS = (
    ("What went ashore at {0}?", "The {2}. Check with the {1}."),
    ("Who signed for the {2}?", "The {1} at {0}."),
    ("Where can I find the {1}?", "Try {0}, near the ferry."),
    ("Any news from {0}?", "The {1} found the {2} there."),
)


def _path(scene):
    return "dialogue/%s/%s/%s.dlg" % scene


def _branch(scene):
    return f"ask_{scene[1]}_about_{scene[2]}"


def generate(seed, count, length, terms):
    rng = Random(seed)
    catalog = [(p, r, c) for p in _PORTS for r in _ROLES for c in _CARGO]
    paths = (terms + 1) // 2
    drafted = min(count, (paths + 1) // 2)
    plan = rng.sample(catalog, count + paths - drafted)
    live, pending = plan[:count], plan[count:]

    # Each path is unique. Branch names are local to a scene and may repeat.
    sources = pending + rng.sample(live, drafted)
    words = [_path(scene) for scene in sources]
    words.extend(_branch(scene) for scene in rng.sample(plan, terms - paths))
    rng.shuffle(words)

    files = []
    for index, scene in enumerate(live):
        role = scene[1].replace("_", " ").capitalize()
        cargo = scene[2].replace("_", " ")
        note = bytearray(
            f"scene {_path(scene)}\n:: {_branch(scene)}\n"
            f"Player: Have you found the {cargo}?\n{role}: I have a few leads.\n",
            "ascii",
        )
        while len(note) < length:
            target = rng.choice(live)
            if target == scene:
                target = live[index - 1]
            port, speaker, item = (s.replace("_", " ") for s in target)
            question, reply = rng.choice(_LEADS)
            turn = (
                f"\n[if {rng.choice(_FLAGS)}] Player: {question}\n"
                f"{role}: {reply}\n"
                f"  -> {_path(target)}#{_branch(target)}\n"
            )
            note.extend(turn.format(port.title(), speaker, item).encode("ascii"))
        files.append(bytes(note[:length]))
    return tuple(files), tuple(word.encode("ascii") for word in words)
