"""Silent PCM bytes needed to pad two shorter tracks to a reference clip."""


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("expected zero through a trillion duration choices")

    # Decode a recording profile. Every grid interval spans whole audio frames.
    profile, rate_index = divmod(seed, 4)
    profile, grid_index = divmod(profile, 4)
    profile, voice_index = divmod(profile, 3)
    profile, room_index = divmod(profile, 3)
    rate = (48_000, 44_100, 32_000, 96_000)[rate_index]
    milliseconds = (20, 10, 50, 100)[grid_index]
    frames = rate * milliseconds // 1000
    voice_bytes = frames * (2, 3, 4)[voice_index]
    room_channels = (2, 6)[profile % 2]
    room_bytes = frames * room_channels * (2, 3, 4)[room_index]

    reference, voice, room = ("var", 0), ("var", 1), ("var", 2)
    bounds = ((n,), (1, 1), (1, 1, 0))
    expr = ("+", ("*", voice_bytes, ("-", reference, voice)),
            ("*", room_bytes, ("-", reference, room)))
    return bounds, expr


def direct(bounds, expr):
    voice_bytes, room_bytes = expr[1][1], expr[2][1]
    total = 0
    for reference in range(bounds[0][0]):
        rooms = range(reference + bounds[2][0])
        for voice in range(reference + bounds[1][0]):
            voice_padding = (reference - voice) * voice_bytes
            for room in rooms:
                total += voice_padding + (reference - room) * room_bytes
    return total
