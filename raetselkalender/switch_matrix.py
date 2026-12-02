"""Binary switch grids, with exact elimination over GF(2)."""
from functools import reduce
from operator import xor
from random import Random

from .puzzle import Puzzle
from .solver import Model

SWITCH_GLYPHS = {"cross": "+", "diagonal": "×", "row": "—"}
CROSS = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))
DIAGONAL = ((0, 0), (-1, -1), (-1, 1), (1, -1), (1, 1))


def switch_masks(size, kinds):
    masks = []
    for index, kind in enumerate(kinds):
        row, col = divmod(index, size)
        if kind == "row":
            masks.append(((1 << size)-1) << (row*size))
        else:
            offsets = CROSS if kind == "cross" else DIAGONAL
            masks.append(sum(1 << (r*size+c) for dy, dx in offsets
                             for r, c in [(row+dy, col+dx)] if 0 <= r < size and 0 <= c < size))
    return tuple(masks)


def switch_basis(masks):
    basis = {}
    for index, mask in enumerate(masks):
        switches = 1 << index
        while mask:
            pivot = mask.bit_length()-1
            if pivot not in basis:
                basis[pivot] = mask, switches
                break
            row, combination = basis[pivot]
            mask ^= row
            switches ^= combination
    return basis


def solve_switches(board, basis):
    switches = 0
    while board:
        pivot = board.bit_length()-1
        if pivot not in basis:
            return None
        row, combination = basis[pivot]
        board ^= row
        switches ^= combination
    return switches


class SwitchPuzzle(Puzzle):
    def check(self, entries):
        if any(key not in self.model.domains or type(value) is not int or value not in (0, 1)
               for key, value in entries.items()):
            return "invalid", []
        if entries.keys() != self.model.domains.keys():
            return "incomplete", []
        masks = self.view["masks"]
        board = reduce(xor, (masks[int(key)] for key in entries if entries[key]), self.view["initial"])
        return ("correct" if board == 0 else "wrong"), []


def switch_matrix(seed, difficulty):
    hard = difficulty == "schwer"
    size = 5 if hard else 3
    rng = Random(seed)
    kinds = ["cross"] * (size*size)
    if hard:
        for index in rng.sample(range(size*size), 6):
            kinds[index] = rng.choice(("diagonal", "row"))
    masks = switch_masks(size, kinds)
    basis = switch_basis(masks)
    start = 0
    while not start:
        start = reduce(xor, rng.sample(masks, rng.randint(8, 12) if hard else rng.randint(3, 5)), 0)
    presses = solve_switches(start, basis)
    solution = {str(i): (presses >> i) & 1 for i in range(size*size)}
    instructions = ("Schalte alle Lampen aus. Ein Schalter mit + kippt seine eigene Lampe und die waagerechten und "
                    "senkrechten Nachbarn. Zwei Betätigungen desselben Schalters heben sich auf.")
    if hard:
        instructions += " × kippt die eigene Lampe und die diagonalen Nachbarn. — kippt die gesamte Zeile."
    unique = len(basis) == len(masks)
    return SwitchPuzzle("schaltmatrix", "Schaltmatrix", instructions, Model(dict.fromkeys(solution, {0, 1}), []),
                        solution, {}, dict(kind="activity", mode="schaltmatrix", size=size,
                                            initial=start, masks=masks, switches=kinds), seed, difficulty,
                        analysis=dict(solution_verified=True, unique=unique, mathematically_unique=unique,
                                      didactic_logical=False, solution_method="binary_gaussian_elimination"))
