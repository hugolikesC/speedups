"""Synthetic queue durations and a paginated music directory."""
from html import escape
from random import Random
from types import MappingProxyType


def _playlist_data(seed):
    draw = Random(seed).random
    cues = []
    for _ in range(45):
        start = 250 * int(draw() * 33)
        length = 250 * (480 + int(draw() * 961))
        cues.append((start, start + length))
    order = sorted(range(len(cues)), key=lambda _: draw())
    return tuple(cues), tuple(order)


def _queue(seed):
    cues, order = _playlist_data(seed)
    index = MappingProxyType({f"track/{i:03d}": pair for i, pair in enumerate(cues)})

    def seconds(key):
        pair = index.get(key)
        if pair is None:
            return None
        start, end = pair
        return (end - start + 500) // 1000

    # Two plays of a looping playlist. The third copy supplies lookahead.
    play = order * 3
    batches = []
    for i in range(2 * len(order)):
        visible = list(play[max(0, i - 2):i + 1])
        remaining = 30 * 60 * 1000
        for track in play[i + 1:i + 1 + len(order)]:
            visible.append(track)
            start, end = cues[track]
            remaining -= end - start
            if remaining <= 0:
                break
        visible.append(play[i])  # The transport bar repeats the current track.
        batches.append([f"track/{track:03d}" for track in visible])
    return "e-queue-seconds", seconds, batches


def _album_data(seed):
    draw = Random(seed ^ 0xA1B5).random
    colors = ("Amber", "Blue", "Glass", "Silver", "Pale", "Velvet", "Neon",
              "Copper", "Paper", "Static", "Hidden", "Quiet", "Golden")
    scenes = ("Tides", "Skyline", "Rain & Rust", "Last Train", "Night's End",
              "Skies", "Crossing", "Echoes", "City Lights", "Dunes", "Harbor")
    edits = ("", " (Live)", " <Reprise>", ' "After Dark"', " (Acoustic)")

    def pick(items):
        return items[int(draw() * len(items))]

    albums = []
    for _ in range(600):
        name = f"{pick(colors)} {pick(scenes)} · Vol. {1 + int(draw() * 9)}"
        released = draw() >= 0.05
        tracks = []
        for _ in range(1 + int(draw() * 15)):
            title = pick(colors) + " " + pick(scenes) + pick(edits)
            duration = 90 + int(draw() * 301)
            tracks.append((title, duration, released and draw() >= 0.15))
        albums.append((name, tuple(tracks)))
    return tuple(albums)


def _directory(seed):
    albums = _album_data(seed)
    index = MappingProxyType({f"album/{i:04d}": a for i, a in enumerate(albums)})

    def card(key):
        album = index.get(key)
        if album is None:
            return None
        name, tracks = album
        total = count = 0
        preview = []
        for title, duration, playable in tracks:
            if playable:
                total += duration
                count += 1
                if count <= 3:
                    preview.append("<li>" + escape(title) + "</li>")
        if not count:
            return None
        minutes, seconds = divmod(total, 60)
        unit = "track" if count == 1 else "tracks"
        return (f"<article><h2>{escape(name)}</h2>"
                f"<p>{count} {unit} · {minutes}:{seconds:02d}</p>"
                f"<ol>{''.join(preview)}</ol></article>")

    order = sorted(range(len(albums)), key=lambda i: (albums[i][0], i))
    pages = [[f"album/{i:04d}" for i in order[start:start + 24]]
             for start in range(0, len(order), 24)]
    return "e-album-cards", card, pages


def cases(seed):
    """Return the same two views in order, each with its own immutable records."""
    yield _queue(seed)
    yield _directory(seed)
