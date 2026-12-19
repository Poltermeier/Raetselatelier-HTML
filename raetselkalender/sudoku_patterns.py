"""Recognize grids built by shifting a single sequence of symbols."""

SUDOKU_PATTERN_TYPES = frozenset({
    "rinjin-sudoku", "sudoku", "formen-sudoku", "kropki-sudoku", "perlenschnursudoku",
    "tuer-an-tuer-sudoku", "fensterkreuz-sudoku", "killer-sudoku", "kakuro-sudoku",
})


def has_cyclic_pattern(solution, size):
    """Find a common cycle even after relabeling or permuting rows and columns."""
    grid = tuple(tuple(solution.get(f"{row},{col}") for col in range(size)) for row in range(size))
    symbols = set(grid[0])
    if len(symbols) != size or None in symbols or any(set(row) != symbols for row in grid):
        return False
    for rows in (grid, tuple(zip(*grid))):
        for base in rows:
            for other in rows:
                successor = dict(zip(base, other))
                cycle = [base[0]]
                while successor[cycle[-1]] != cycle[0]:
                    cycle.append(successor[cycle[-1]])
                if len(cycle) != size:
                    continue
                shifts = {base}
                row = base
                for _ in range(size - 1):
                    row = tuple(successor[value] for value in row)
                    shifts.add(row)
                # Two traded rows or columns can disguise the same pattern.
                if sum(row in shifts for row in rows) >= size - 2:
                    return True
    return False
