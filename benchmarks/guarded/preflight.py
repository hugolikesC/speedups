"""Conservative finite-fragment admission for the trusted generated transfers."""

from collections import namedtuple
import re

from patterns import need

LIMIT = 2_000_000
Atom = namedtuple("Atom", "match low paths")
REPEAT = re.compile(r"\{([0-9]{1,3})(?:,([0-9]{1,3}))?\}")
NAME = re.compile(r"\?P<[A-Za-z_][A-Za-z_0-9]*>")


class Parser:
    """Only repeat a single character atom. Groups can be optional."""

    def __init__(self, raw):
        self.raw = raw
        self.s = raw.decode("latin-1") if type(raw) is bytes else raw
        self.i = 0

    def take(self, token):
        if self.s.startswith(token, self.i):
            self.i += len(token)
            return True
        return False

    def atom(self):
        start, s = self.i, self.s
        if self.take("["):
            self.take("^")
            self.take("]")
            while self.i < len(s) and s[self.i] != "]":
                self.i += 2 if s[self.i] == "\\" else 1
            need(self.take("]"), "class")
        elif self.take("\\"):
            need(self.i < len(s), "escape")
            escaped = s[self.i]
            self.i += 1
            need(escaped not in "123456789z", "unsupported escape")
            if escaped == "0":
                for _ in range(2):
                    if self.i < len(s) and s[self.i] in "01234567":
                        self.i += 1
            elif escaped in "xuU":
                self.i += dict(x=2, u=4, U=8)[escaped]
            elif escaped == "N":
                end = s.find("}", self.i)
                need(end >= 0, "Unicode character name")
                self.i = end+1
        else:
            need(s[self.i] not in "?*+{", "quantifier")
            self.i += 1
        low, choices = None, 1
        if self.take("?"):
            low, choices = 0, 2
        elif s.startswith("{", self.i):
            m = REPEAT.match(s, self.i)
            need(m is not None, "bounded repeat required")
            low = int(m[1])
            high = int(m[2] or m[1])
            need(low <= high <= 128, "repeat bounds")
            choices = high-low+1
            self.i = m.end()
        atom = re.compile(self.raw[start:self.i])
        return Atom(atom.match, low, choices)

    def sequence(self):
        nodes = []
        while self.i < len(self.s) and self.s[self.i] not in ")|":
            if not self.take("("):
                nodes.append(self.atom())
                continue
            if not self.take("?:") and self.s.startswith("?", self.i):
                name = NAME.match(self.s, self.i)
                need(name is not None, "unsupported group")
                self.i = name.end()
            branches = [self.sequence()]
            while self.take("|"):
                branches.append(self.sequence())
            need(self.take(")"), "unclosed group")
            if self.take("?"):
                branches.append(())
            nodes.append(tuple(branches))
        return tuple(nodes)

    def parse(self):
        nodes = self.sequence()
        need(self.i == len(self.s), "expected a sequence")
        need(re.compile(self.raw).groups <= 6, "capture count")
        return nodes


def paths(nodes):
    # Upper bound on paths before considering the actual input.
    total = 1
    for node in nodes:
        total *= node.paths if type(node) is Atom else sum(map(paths, node))
    return total


def accepts(nodes, text, pos, budget):
    """Explore the finite greedy choices until success or exhaustion.

    No backreferences or assertions about captures exist in this grammar,
    so the only continuation state needed for this check is the offset.
    """
    budget[0] -= 1
    need(budget[0] >= 0, "suffix work budget")
    if not nodes:
        return True
    node, rest = nodes[0], nodes[1:]
    if type(node) is tuple:
        for branch in node:
            if accepts(branch + rest, text, pos, budget):
                return True
        return False
    m = node.match(text, pos)
    if m is None:
        return False
    if node.low is None:
        return accepts(rest, text, m.end(), budget)
    for end in range(m.end(), pos+node.low-1, -1):
        if accepts(rest, text, end, budget):
            return True
    return False


def shape(sample):
    need(type(sample) is tuple and len(sample) == 4, "shape")
    marker, unless, suffix, docs = sample
    kind = type(marker)
    need(kind in (str, bytes) and type(unless) is type(suffix) is kind, "pattern type")
    need(1 <= len(marker) <= 32 and 1 <= len(unless) <= 32 and len(suffix) <= 256, "pattern size")
    need(type(docs) is tuple and 1 <= len(docs) <= 128 and
         all(type(doc) is kind for doc in docs), "document inventory")
    need(16_384 <= sum(map(len, docs)) <= 98_304, "document size")


def positions(marker, unless, suffix, documents, historical=False):
    """Admit only bounded transfers. Include blocked and overlapping starts."""
    count = blocked = 0
    starts = []
    for doc in documents:
        pos = doc.find(marker)
        while pos >= 0:
            count += 1
            blocked += doc.endswith(unless, 0, pos)
            if not historical:
                need(count <= 16_384, "marker count")
                starts.append((doc, pos+len(marker)))
            pos = doc.find(marker, pos+1)
    if not historical:
        nodes = Parser(suffix).parse()
        if count * (len(suffix)+1) * paths(nodes) > LIMIT:
            budget = [LIMIT]
            for text, pos in starts:
                accepts(nodes, text, pos, budget)
    return count, blocked
