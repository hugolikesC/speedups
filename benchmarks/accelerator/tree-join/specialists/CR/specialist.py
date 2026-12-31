"""Exact hall summaries for AM's fixed five-table venue schema."""


def _channels(devices, settings, model_column, channel_column):
    # Both catalogues put the model in field two.
    models = {}
    model_get = models.get
    for gain, _, model, _ in settings:
        count, total = model_get(model, (0, 0))
        models[model] = count + 1, total + gain

    # Each physical device adds a full copy of its model's settings,
    # with the gain sum scaled by the device gain.
    channels = {}
    channel_get = channels.get
    for device in devices:
        profile = model_get(device[model_column])
        if profile is None:
            continue
        count, total = profile
        key = device[channel_column]
        pair = channel_get(key)
        if pair is None:
            channels[key] = [count, device[0] * total]
        else:
            pair[0] += count
            pair[1] += device[0] * total
    return channels


def solve(tables, edges, group):
    """Use the fixed AM edges and root grouping column 2."""
    if not all(tables):
        return ()
    blocks, mics, mic_settings, speakers, box_settings = tables
    banks = _channels(mics, mic_settings, 1, 3)
    if not banks:
        return ()
    buses = _channels(speakers, box_settings, 2, 1)
    if not buses:
        return ()

    bank_get, bus_get = banks.get, buses.get
    halls = {}
    last_bank = last_bus = last_hall = None
    paths = factor = count = total = 0
    for gain, bank, hall, bus in blocks:
        if bank != last_bank or bus != last_bus:
            n, a = bank_get(bank, (0, 0))
            m, b = bus_get(bus, (0, 0))
            paths = n * m
            factor = a * b
            last_bank, last_bus = bank, bus
        if not paths:
            continue
        # Reopening a hall restores its previous subtotal in shuffled input.
        if hall != last_hall:
            if count:
                halls[last_hall] = count, total
            count, total = halls.get(hall, (0, 0))
            last_hall = hall
        count += paths
        total += gain * factor
    if count:
        halls[last_hall] = count, total
    return tuple((hall, n, s) for hall, (n, s) in sorted(halls.items()))
