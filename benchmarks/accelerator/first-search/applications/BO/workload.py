"""Search exported help pages for a drawing application.

An editor checks tool names, section paths and complete article titles in
the desktop manual. Some proposed links point to team edition articles
that share the same tool and section but are absent from this edition.
"""

from random import Random


TOOLS = (
    "Pen", "Pencil", "Ink", "Arc", "Line", "Line art", "Brush", "Fill",
    "Fill brush", "Text", "Text box", "Mask", "Crop", "Shape", "Ruler",
    "Grid", "Arrow", "Stamp", "Eraser", "Gradient",
)

ARTICLES = (
    ("Panel", "Opening the panel", "Choose the tool icon, then select Show options."),
    ("Panel", "Pinning the panel", "Select the pin to keep controls visible between edits."),
    ("Layout", "Moving controls", "Drag the panel title to a different edge of the canvas."),
    ("Layout", "Using compact mode", "Select Compact to replace button labels with icons."),
    ("Presets", "Saving a preset", "Select Save as and give the current settings a name."),
    ("Presets", "Renaming a preset", "Open the preset menu and edit the selected name."),
    ("Presets", "Restoring defaults", "Select the original preset and choose Apply."),
    ("Keys", "Assigning a shortcut", "Click the shortcut field and press the desired keys."),
    ("Keys", "Removing a shortcut", "Select the current binding and choose Clear."),
    ("Preview", "Showing changes", "Enable Live preview before adjusting a setting."),
    ("Preview", "Comparing two settings", "Hold Compare to view the previous setting."),
    ("History", "Undoing a change", "Choose Undo to reverse the latest edit."),
    ("History", "Repeating a change", "Select the last action and choose Repeat."),
    ("Help", "Showing tooltips", "Enable Hints and rest the pointer over a control."),
    ("Help", "Finding examples", "Open Examples and pick a sample drawing."),
    ("Panel", "Closing the panel", "Click the close button to hide the controls."),
)

TEAM_ARTICLES = (
    "Presets / Saving a preset for a team",
    "Presets / Renaming a preset across workspaces",
    "History / Undoing a change in a shared drawing",
    "Layout / Moving controls between team layouts",
    "Preview / Showing changes from other editors",
)

NOTES = (
    "For a quick practice session, open a copy of the sample poster and try the steps on a separate layer.",
    "On a small display, hide the colour palette to leave enough room for both the panel and the drawing.",
    "If the panel looks different, switch to the standard workspace to follow the steps in this example.",
    "To return to your previous layout, select its name from the workspace menu above the drawing area.",
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    tools = rng.sample(TOOLS, min(count, len(TOOLS)))
    pages, sections, titles = [], {}, {}
    for page in range(count):
        tool = tools[page % len(tools)]
        text = f"Drawing tools | {tool} | Manual page {page + 1}\n"
        order = rng.sample(ARTICLES, len(ARTICLES))
        for index in range(length // 100 + 1):
            section, task, step = order[index % len(order)]
            path = f"{tool} settings / {section}"
            title = f"{path} / {task}"
            if len(text) + len(title) + 1 <= length:
                sections[path] = None
                titles[title] = None
            text += (f"\n{title}\nSelect {tool} in the drawing toolbar. {step} "
                     f"Return to the canvas to continue working with {tool}.\n"
                     f"{rng.choice(NOTES)}\n")
            if len(text) >= length:
                break
        pages.append(text[:length].encode("ascii"))

    extras = [f"{tool} settings / {title}" for tool in tools for title in TEAM_ARTICLES]
    labels = rng.sample(tools, min(len(tools), terms // 4))
    labels += rng.sample(list(sections), min(len(sections), terms // 4))
    labels += rng.sample(extras, terms // 3)
    labels += rng.sample(list(titles), terms - len(labels))
    rng.shuffle(labels)
    return tuple(pages), tuple(label.encode("ascii") for label in labels)
