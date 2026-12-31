"""Budget balances for choosing a rehearsal session and a visiting coach."""


SOURCE = "sum(scene[3] - scene[0] * scene[2] - session[1] * session[2] - session[3] - coach[0] - (scene[1] + coach[2]) * coach[3] for scene in scenes for session in sessions if scene[1] <= session[2] for coach in coaches if coach[1] >= scene[0])"


def direct(data):
    scenes = data["scenes"]
    sessions = data["sessions"]
    coaches = data["coaches"]
    return sum(
        scene[3] - scene[0] * scene[2] - session[1] * session[2] - session[3]
        - coach[0] - (scene[1] + coach[2]) * coach[3]
        for scene in scenes
        for session in sessions if scene[1] <= session[2]
        for coach in coaches if coach[1] >= scene[0]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 scenes")
    # Fixed integer recurrence so the same seed gives the same option lists.
    state = seed & ((1 << 64) - 1)

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state >> 32) % limit

    scenes = []
    for i in range(n):
        # Rotate through four cast sizes from small scenes to ensemble pieces.
        tier = i % 4
        actors = 2 + 3 * tier + draw(3)
        duration = 15 * (2 + tier + draw(2))
        stipend = duration * (50 + draw(31))
        budget = actors * duration * 65 + 14000 + draw(6001)
        scenes.append((actors, duration, stipend, budget))

    # Booking number, room rate per minute, paid minutes, equipment fee.
    sessions = tuple(
        (number, 65 + draw(61), 15 * (3 + draw(6)), 250 * draw(9))
        for number in range((n + 1) // 2)
    )

    # Call fee, maximum cast size, preparation minutes, rate per minute.
    coaches = []
    for _ in range((n + 2) // 3):
        capacity = 5 + draw(12)
        rate = 50 + 3 * capacity + draw(35)
        coaches.append((500 * (1 + draw(6)), capacity, 5 * (1 + draw(5)), rate))
    return {"scenes": tuple(scenes), "sessions": sessions, "coaches": tuple(coaches)}
