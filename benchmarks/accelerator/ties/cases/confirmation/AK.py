"""Seed relay teams from a merged set of heat entries."""

import random


TITLE = "Relay heat seeding by qualifying time and club"
DESCRIPTION = (
    "Shuffled 4x400 relay entries compete for the faster heats by qualifying time "
    "in centiseconds, with ties broken by club name after case folding and whitespace normalization."
)

_PLACES = ("Copper Hill", "Pine Vale", "Reed Lake", "Slate Bay", "Hazel Park")
_CLUBS = ("Harriers", "Striders", "Athletics", "Track Club")


def make(n, seed):
    rng = random.Random(seed)
    ties = n // 16
    marks = rng.sample(range(18000, 30001), n - ties)
    marks.extend(marks[:ties])
    entries = []
    for bib, mark in enumerate(marks, 1):
        gap = rng.choice((" ", "  ", "   "))
        club = rng.choice(_PLACES) + gap + rng.choice(_CLUBS)
        if rng.randrange(2):
            club = club.upper()
        entries.append((mark, club, bib))
    rng.shuffle(entries)
    return tuple(entries)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return max(1, n // 2)
