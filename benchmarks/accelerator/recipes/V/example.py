"""Render a workshop's request board and mark routing tags on every card."""

import random
import re


_TAG = r"(?<!\S)#([a-z][a-z0-9]*(?:-[a-z0-9]+)*)(?=[.,!]|\s|$)"


def label():
    return "Workshop request cards and routing tag highlights"


def _resolve(ticket, read):
    request = read(ticket)
    _, material, _, slot, _ = request
    location = read(material)
    return request, location, read(location), read(slot)


def _plan(details):
    request, location, (stock, bin_note), (owner, tool_note) = details
    bench, _, quantity, _, _ = request
    booking = "open" if owner is None else "booked" if owner == bench else "busy"
    return request, location, max(0, quantity - stock), booking, bin_note, tool_note


def _render(plan):
    request, location, missing, booking, bin_note, tool_note = plan
    bench, material, quantity, slot, note = request
    supply = f"short {missing}" if missing else "ready"
    return (f"{bench} | {quantity} {material} from {location} ({supply})\n"
            f"{slot} ({booking})\n{note}\n{bin_note}\n{tool_note}")


def direct(payload):
    initial, frames = payload
    fields = dict(initial)
    read = fields.__getitem__
    find = re.compile(_TAG).finditer
    replies = []
    for edits, tickets in frames:
        fields.update(edits)
        cards = []
        for ticket in tickets:
            text = _render(_plan(_resolve(ticket, read)))
            marks = tuple((m[1], m.span()) for m in find(text))
            cards.append((ticket, text, marks))
        replies.append(tuple(cards))
    return tuple(replies)


def integrated(engine, payload):
    initial, frames = payload
    board = engine.watch(_resolve, dict(initial)).then(_plan).then(_render)
    tags = engine.search(_TAG)
    replies = []
    for edits, tickets in frames:
        texts = board.apply(tickets, dict(edits))
        matches = tags.apply(texts)
        cards = []
        for ticket, text, row in zip(tickets, texts, matches):
            marks = tuple((hit.values[1], hit.spans[0]) for hit in row)
            cards.append((ticket, text, marks))
        replies.append(tuple(cards))
    return tuple(replies)


def _stream(rng, turnover):
    materials = ("felt", "card", "foil", "cork", "mesh", "vinyl", "canvas", "ribbon")
    slots = tuple(f"{tool} {hour}" for tool in ("Press", "Punch", "Loom", "Cutter",
                                              "Stitcher", "Embosser")
                  for hour in ("9am", "10am", "11am", "1pm", "2pm", "3pm"))
    benches = tuple(f"B{i}" for i in range(1, 9))
    bin_notes = ("Use #offcuts first.", "Check #stores.", "Top shelf.", "In blue tray.")
    tool_notes = ("Return jig to #desk.", "Sign out at #tool-room.", "Wipe table.")
    notes = ("Kit for #arts.", "Ask #desk for sample.", "Use template 2.",
             "Match #display case.", "Set aside for #arts and #stalls.", "Box #3.")

    def booking():
        owner = rng.choice(benches) if rng.randrange(4) else None
        return owner, rng.choice(tool_notes)

    def requests(start):
        return {f"R{start + i}": (bench, rng.choice(materials), rng.randint(1, 12),
                                  rng.choice(slots), rng.choice(notes))
                for i, bench in enumerate(benches * 6, 1)}

    racks = {item: (f"A{i}", f"B{i + 10}") for i, item in enumerate(materials, 1)}
    bins = tuple(place for pair in racks.values() for place in pair)
    active = {item: rng.choice(pair) for item, pair in racks.items()}
    stock = {place: (rng.randint(0, 25), rng.choice(bin_notes)) for place in bins}
    jobs = requests(0)
    initial = {**active, **stock, **jobs, **{slot: booking() for slot in slots}}
    order = list(jobs)
    frames = [((), tuple(order))]
    for step in range(1, 16):
        edits = {}
        if turnover:
            # A new open day brings new tickets, replenished bins and a new rota.
            jobs = requests(step * len(jobs))
            order = list(jobs)
            edits.update(jobs)
            edits.update((slot, booking()) for slot in slots)
            edits.update((place, (rng.randint(0, 25), rng.choice(bin_notes)))
                         for place in bins)
        else:
            place = active[rng.choice(materials)]
            edits[place] = rng.randint(0, 25), stock[place][1]
            edits[rng.choice(slots)] = booking()
            if step % 3 == 0:
                ticket = rng.choice(order)
                bench, item, quantity, _, note = jobs[ticket]
                edits[ticket] = jobs[ticket] = bench, item, quantity, rng.choice(slots), note
                order.remove(ticket)
                order.insert(0, ticket)

        if turnover or step % 4 == 0:
            item = rng.choice(materials)
            a, b = racks[item]
            edits[item] = active[item] = b if active[item] == a else a
        frames.append((tuple(edits.items()), tuple(order)))
    return tuple(initial.items()), tuple(frames)


def inputs(seed):
    rng = random.Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
