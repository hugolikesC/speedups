"""Curated routes through the recent first-run reports."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Group:
    title: str
    label: str
    color: str
    prompt: str
    subtitle: str
    intro: str
    caution: str
    papers: tuple
    manuals: tuple


GROUPS = (
    Group(
        "One launch or several", "Launch costs", "#67eeef",
        "Can several requests travel together?", "Count startup and output.",
        "Start a timer before opening the program. Stop it when the last answer reaches the caller. "
        "A single launch can pay for several independent requests. The useful comparison includes any delay "
        "from waiting for that group to form.",
        "Keep one input alone as a control. Then try 32 inputs that are already available. Finally make every "
        "input different so grouping has to earn its cost.",
        ("fresh-process", "first-command", "first-command/packets", "first-command/combined",
         "first-command/combined/overlap/full"),
        ("first-run", "first-install")),
    Group(
        "Which rows matter", "Table sums", "#93beff",
        "Does the result need every matching pair?", "Add totals without listing pairs.",
        "When the output is a number, collecting every matching row can dominate the work. Start with the "
        "join and check which columns participate in the result. Compare the arithmetic alone with a query "
        "that must also read the input.",
        "Change the number of matching rows without changing the table sizes. A table with no matches "
        "is a useful control for the cost of preparing an index.",
        ("tree-join", "sum-query", "query-command", "sum-query/corpus"),
        ("sums",)),
    Group(
        "How many combinations", "Nested loops", "#b9a0ff",
        "Do you need every combination or just its total?", "Replace a loop with a formula.",
        "A nested loop can describe choices, panel layouts or a set of possible configurations. If a total "
        "is the only output, separate quantities that depend on one choice from those that depend on two. "
        "Some familiar sums then apply even to very large spaces.",
        "Check the exact endpoints on a hand-sized example. A constant-time formula can be consistently "
        "wrong by one row when a loop has an exclusive stopping point.",
        ("expressions", "cartesian", "range-sums", "range-command"),
        ("range-sums",)),
    Group(
        "Skip repeated steps", "Repeated steps", "#ffc574",
        "Does the same update happen again?", "Jump over a repeated route.",
        "Repeated arithmetic assignments and walks on a fixed route have different inputs, but both can "
        "reuse structure within the very first calculation. Read the update rule or route once, then ask "
        "how much of the journey can be skipped.",
        "Try zero updates, a single step, a complete cycle and a final partial cycle. Record the end state "
        "as well as the accumulated cost.",
        ("periodic", "assignments", "step-command", "workflow-steps", "walk-command"),
        ("periodic", "walk")),
    Group(
        "Locate rate changes", "Changing rates", "#ff9eaf",
        "Can a few changes describe a long schedule?", "Keep the points where rules change.",
        "A schedule may contain a million positions but only a few places where the active charge changes. "
        "Read the rules for isolated exceptions, then look at how the input reader and command startup "
        "change the result.",
        "Place a threshold exactly on a sample, then move it one unit to either side. Include overlapping "
        "events, empty intervals and a very short schedule.",
        ("piecewise", "piecewise/short", "piecewise/overlap", "event-load", "conditional-sums",
         "piecewise/command", "first-command/fast-curve"),
        ("conditional",)),
    Group(
        "Whole units and fees", "Whole units", "#96efab",
        "What if rounding changes the charge?", "Count boxes, plateaus and ties.",
        "One more item can require a whole new box. Whole-unit counts can be summed exactly without visiting "
        "each order, even when a date or a quantity changes the rate. Compare the cost of reading a formula "
        "with the cost of receiving its coefficients directly.",
        "Use a decreasing quantity as well as a rising one. Check whether a tied value is reached, repeated "
        "or skipped. A negative fraction must round down.",
        ("rounded", "rounded/interface/readers/launch", "blended", "lattice-sums"),
        ("rounded", "tiered", "paired")),
)
HUB = "First-run field guide"
CHART = "Map 09 · First answer.canvas"
FOLDER = "01 First runs/Field guide"
INDEX = "First-run measurements"
TOOLS = "First-run tools by input"
