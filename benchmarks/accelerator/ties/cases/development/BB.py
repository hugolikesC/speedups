"""Choose cookbook recipes to bring into a meal plan."""

import random


TITLE = "Meal planner recipes by last menu and cooking time"
DESCRIPTION = "The planner lists unused cookbook recipes first, then those used least recently, breaking ties by shorter cooking time."

_FLAVORS = ("Ginger", "Sesame", "Lemon", "Garlic", "Basil", "Chili", "Coconut")
_DISHES = ("rice", "noodles", "potatoes", "soup", "flatbread", "pasta")


def make(n, seed):
    rng = random.Random(seed)
    planned = 3 * n // 8
    # Menu numbers increase over time. A few menus featured two recipes.
    paired = planned // 8
    menus = rng.sample(range(1, 2 * n + 1), planned - paired)
    last_used = menus + menus[:paired] + [0] * (n - planned)
    rows = []
    for recipe_id, last_menu in enumerate(last_used, 1):
        title = rng.choice(_FLAVORS) + " " + rng.choice(_DISHES)
        minutes = 5 * rng.randint(2, 18)
        rows.append((recipe_id, title, last_menu, minutes))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[2]


def secondary(row):
    return row[3]


def limit(n):
    return max(1, n // 2)
