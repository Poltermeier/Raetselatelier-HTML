"""Relations entered in an Einstein grid, independent of the puzzle solution."""


class EinsteinRelations:
    def __init__(self, groups, marks):
        self.groups = {key: group for group, entries in enumerate(groups) for key in entries}
        self.roots = {key: key for key in self.groups}
        for (a, b), matches in marks.items():
            if matches:
                self.roots[self.root(a)] = self.root(b)
        self.components = {}
        for key, group in self.groups.items():
            self.components.setdefault(self.root(key), set()).add(group)
        self.excluded = {frozenset((self.root(a), self.root(b)))
                         for (a, b), matches in marks.items() if not matches}

    def root(self, key):
        while self.roots[key] != key:
            key = self.roots[key]
        return key

    def match(self, a, b):
        """True for an established match, False for an exclusion, None for open."""
        a, b = self.root(a), self.root(b)
        if a == b:
            return True
        if self.components[a] & self.components[b] or frozenset((a, b)) in self.excluded:
            return False
        return None

    def house_assignments(self, houses):
        positions = {self.root(house): index for index, house in enumerate(houses)}
        return {key: positions[self.root(key)] for key, group in self.groups.items()
                if group != 0 and self.root(key) in positions}
