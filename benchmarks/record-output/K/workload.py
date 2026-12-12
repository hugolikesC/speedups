"""Two generated views of a worker fleet and its dispatch queues."""
from copy import deepcopy
from random import Random


def _snapshot(bindings, versions):
    """Publish independent containers and only the versions visible this poll."""
    table = bindings.copy()
    visible = {v: deepcopy(versions[v]) for v in dict.fromkeys(table.values())}
    return table, visible


def _rollout(draw):
    # Each site runs eight replicas of each service. The dashboard uses site
    # display names, not DNS hostnames. All replicas can share a policy.
    services = (("preview", 4, 90), ("export", 2, 300), ("index", 3, 180))
    profiles, roster, groups = {}, {}, []
    for site in ("Montréal", "Zürich", "Tokyo"):
        for service, slots, timeout in services:
            base = len(profiles)
            for release, accepting in ((7, True), (7, False), (8, True)):
                profiles[len(profiles)] = {
                    "release": release,
                    "accepting": accepting,
                    "reason": None if accepting else "upgrade",
                    "limits": {"parallel": slots, "timeout_s": timeout},
                    "queues": [
                        {"name": f"{site}/{service}.urgent", "weight": 4},
                        {"name": f"{site}/{service}.normal", "weight": 1},
                    ],
                }
            replicas = [f"{site}/{service}/worker-{i:02d}" for i in range(1, 9)]
            roster.update(dict.fromkeys(replicas, base))
            draw.shuffle(replicas)
            groups.append((base, replicas))

    frames = [_snapshot(roster, profiles)]
    for wave in range(8):
        # One replica per site and service drains, disconnects, then registers
        # under its original slot name. A health check precedes the next wave.
        for base, replicas in groups:
            roster[replicas[wave]] = base + 1
        frames.append(_snapshot(roster, profiles))
        for _, replicas in groups:
            del roster[replicas[wave]]
        frames.append(_snapshot(roster, profiles))
        for base, replicas in groups:
            roster[replicas[wave]] = base + 2
        frames.append(_snapshot(roster, profiles))
        frames.append(_snapshot(roster, profiles))
    return frames


def _dispatch(draw):
    # A job card is an immutable [ticket, item count] pair. Position and
    # running status belong to its slot name, never to the card itself.
    first = draw.randrange(10000, 90000)
    cards = {}

    def admit():
        ticket = first + len(cards)
        cards[ticket] = [ticket, draw.randrange(1, 65)]
        return ticket

    lanes = {}
    for name in ("preview", "export", "index", "archive"):
        running = [admit() for _ in range(6)]
        waiting = [admit() for _ in range(18)]
        lanes[name] = running, waiting, {}

    retried = set()
    frames = []
    for tick in range(24):
        board = {}
        for lane, (running, waiting, delayed) in lanes.items():
            if tick:
                free = draw.sample(range(len(running)), draw.randrange(2, 7))
                # At most one transient failure per lane and poll. It leaves
                # the board for two whole polls, then rejoins at the tail.
                ticket = running[free[0]]
                if ticket not in retried and draw.randrange(5) == 0:
                    delayed[tick + 2] = ticket
                    retried.add(ticket)
                for index, job in zip(free, waiting):
                    running[index] = job
                del waiting[:len(free)]
                if tick in delayed:
                    waiting.append(delayed.pop(tick))
                while len(waiting) < 18:
                    waiting.append(admit())

            for slot, job in enumerate(running, 1):
                board[f"{lane}/worker/{slot:02d}"] = job
            for rank, job in enumerate(waiting, 1):
                board[f"{lane}/waiting/{rank:02d}"] = job
        frames.append(_snapshot(board, cards))
    return frames


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    source = Random(seed)
    return {
        "worker-pool-rollout": _rollout(Random(source.getrandbits(64))),
        "job-queue-turnover": _dispatch(Random(source.getrandbits(64))),
    }
