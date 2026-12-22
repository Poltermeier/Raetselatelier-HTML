"""Abalone rules and an alpha-beta opponent with four levels.

The search, its evaluation weights and the levels are ported from
"abalone-game" by Itay Benben (MIT License, see third_party/abalone-game-MIT.txt).
The port updates the evaluation move by move, because Python is slower.
"""
from random import Random
from time import monotonic
from typing import NamedTuple

PLAYER, ENGINE = 1, -1
TO_WIN = 6
# Clockwise axial directions, starting with "right".
DIRECTIONS = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))
COORDS = tuple((q, r) for r in range(-4, 5) for q in range(max(-4, -4-r), min(4, 4-r)+1))
CELLS = len(COORDS)
# A cell outside the board. The search stores the value 2 there.
OFF = CELLS
INDEX = {coord: i for i, coord in enumerate(COORDS)}
NEIGHBORS = tuple(tuple(INDEX.get((q+dq, r+dr), OFF) for dq, dr in DIRECTIONS)
                  for q, r in COORDS) + ((OFF,)*6,)
DISTANCE = tuple(max(abs(q), abs(r), abs(q+r)) for q, r in COORDS)


def starting_board():
    board = [0]*CELLS
    for i, (q, r) in enumerate(COORDS):
        if r >= 3 or r == 2 and -2 <= q <= 0:
            board[i] = PLAYER
        elif r <= -3 or r == -2 and 0 <= q <= 2:
            board[i] = ENGINE
    return tuple(board)


class Move(NamedTuple):
    changes: tuple  # (cell, new value) pairs
    pushed: bool = False
    captured: bool = False


def group_line(cells):
    """Sort one to three adjacent marbles in a row. Returns None for any other shape."""
    cells = sorted(cells)
    if len(cells) == 1:
        return tuple(cells), None
    if 2 <= len(cells) <= 3:
        for direction in range(6):
            if all(NEIGHBORS[a][direction] == b for a, b in zip(cells, cells[1:])):
                return tuple(cells), direction
    return None


def group_move(board, side, cells, direction):
    """The move of a selected group in one direction, or None if the rules forbid it."""
    line = group_line(cells)
    if line is None or any(board[cell] != side for cell in cells):
        return None
    cells, axis = line
    value = (*board, 2)
    if axis is not None and direction % 3 != axis % 3:
        targets = [NEIGHBORS[cell][direction] for cell in cells]
        if any(value[cell] for cell in targets):
            return None
        return Move((*((cell, 0) for cell in cells), *((cell, side) for cell in targets)))
    tail, front = (cells[0], cells[-1]) if direction == axis else (cells[-1], cells[0])
    ahead = NEIGHBORS[front][direction]
    if value[ahead] == 0:
        return Move(((tail, 0), (ahead, side)))
    count, behind = 0, ahead
    while value[behind] == -side:
        count += 1
        behind = NEIGHBORS[behind][direction]
    if not 0 < count < len(cells):
        return None
    if behind == OFF:
        return Move(((tail, 0), (ahead, side)), True, True)
    if value[behind]:
        return None
    return Move(((tail, 0), (behind, -side), (ahead, side)), True)


def legal_moves(board, side):
    """Every legal move, in the order used by the search."""
    b = [*board, 2] if len(board) == CELLS else board
    moves = []
    add = moves.append
    for front in range(CELLS):
        if b[front] != side:
            continue
        near = NEIGHBORS[front]
        for d in range(6):
            ahead = near[d]
            there = b[ahead]
            if there == side or there == 2:
                continue
            back = near[d-3]
            second = b[back] == side
            if there == 0:
                add(Move(((front, 0), (ahead, side))))
                if second:
                    add(Move(((back, 0), (ahead, side))))
                    third = NEIGHBORS[back][d-3]
                    if b[third] == side:
                        add(Move(((third, 0), (ahead, side))))
                continue
            if not second:
                continue
            third = NEIGHBORS[back][d-3]
            has_third = b[third] == side
            behind = NEIGHBORS[ahead][d]
            if b[behind] != -side:
                tails = (back, third) if has_third else (back,)
            elif has_third:
                behind = NEIGHBORS[behind][d]
                tails = (third,)
            else:
                continue
            if behind == OFF:
                for tail in tails:
                    add(Move(((tail, 0), (ahead, side)), True, True))
            elif b[behind] == 0:
                for tail in tails:
                    add(Move(((tail, 0), (behind, -side), (ahead, side)), True))
        for axis in range(3):
            middle = near[axis]
            if b[middle] != side:
                continue
            last = NEIGHBORS[middle][axis]
            for d in (axis+1, axis+2, axis+4, (axis+5) % 6):
                d %= 6
                a, c = near[d], NEIGHBORS[middle][d]
                if b[a] or b[c]:
                    continue
                add(Move(((front, 0), (middle, 0), (a, side), (c, side))))
                if b[last] == side:
                    e = NEIGHBORS[last][d]
                    if b[e] == 0:
                        add(Move(((front, 0), (middle, 0), (last, 0), (a, side), (c, side), (e, side))))
    return moves


# Rim cells from which a marble can leave the board, with the four cells behind each.
RIM = tuple((cell, one := NEIGHBORS[cell][d-3], two := NEIGHBORS[one][d-3], three := NEIGHBORS[two][d-3],
             NEIGHBORS[three][d-3])
            for cell in range(CELLS) if DISTANCE[cell] == 4 for d in range(6) if NEIGHBORS[cell][d] == OFF)


def captures(b, side):
    moves = []
    for cell, one, two, three, four in RIM:
        if b[cell] != -side:
            continue
        if b[one] == side:
            if b[two] == side:
                moves.append(Move(((two, 0), (cell, side)), True, True))
                if b[three] == side:
                    moves.append(Move(((three, 0), (cell, side)), True, True))
        elif b[one] == -side and b[two] == b[three] == b[four] == side:
            moves.append(Move(((four, 0), (one, side)), True, True))
    return moves


class Level(NamedTuple):
    depth: int
    seconds: float
    noise: int
    random_chance: float


LEVELS = {
    "leicht": Level(1, .15, 900, .22),
    "mittel": Level(3, .45, 240, .03),
    "schwer": Level(7, 1.2, 40, 0),
    "experte": Level(12, 3, 0, 0),
}
MATERIAL, CENTER, COHESION, RISK = 2300, 15, 5, 7
WIN, INFINITE = 10**7, 10**9
REPETITION = 240
RISKS = tuple(max(0, distance-2) for distance in DISTANCE) + (0,)
_random = Random(0x9E3779B9)
HASHES = {side: tuple(_random.getrandbits(62) for _ in range(CELLS)) for side in (PLAYER, ENGINE)}
TURN_HASH = _random.getrandbits(62)


def board_hash(board):
    result = 0
    for cell, value in enumerate(board[:CELLS]):
        if value:
            result ^= HASHES[value][cell]
    return result


def piece_value(b, cell, side):
    """What a marble adds to the evaluation, including its effect on the neighbors."""
    risk = RISKS[cell]
    value = CENTER*(4-DISTANCE[cell])
    enemy = -side
    for other in NEIGHBORS[cell]:
        there = b[other]
        if there == side:
            value += 2*COHESION
        elif there == enemy:
            value += RISK*(RISKS[other]-risk)
    return side*value


def evaluate(board):
    """The position without captured marbles, seen from the player's side."""
    b = [0]*CELLS + [2]
    total = 0
    for cell, side in enumerate(board[:CELLS]):
        if side:
            total += piece_value(b, cell, side)
            b[cell] = side
    return total


class TimeUp(Exception):
    pass


class Search:
    def __init__(self, board, scores, seconds):
        self.b = [*board, 2]
        self.scores = dict(scores)
        self.value = evaluate(board) + MATERIAL*(self.scores[PLAYER]-self.scores[ENGINE])
        self.hash = board_hash(board)
        self.deadline = monotonic()+seconds
        self.table = {}
        self.history = {}

    def play(self, move, side):
        b = self.b
        value, key = self.value, self.hash
        undo = value, key, [(cell, b[cell]) for cell, _ in move.changes]
        for cell, after in move.changes:
            before = b[cell]
            if before:
                value -= piece_value(b, cell, before)
                key ^= HASHES[before][cell]
            b[cell] = after
            if after:
                value += piece_value(b, cell, after)
                key ^= HASHES[after][cell]
        if move.captured:
            self.scores[side] += 1
            value += side*MATERIAL
        self.value, self.hash = value, key
        return undo

    def undo(self, move, side, undo):
        self.value, self.hash, cells = undo
        for cell, value in cells:
            self.b[cell] = value
        if move.captured:
            self.scores[side] -= 1

    def order(self, moves, first):
        history = self.history
        return sorted(moves, key=lambda move: (move == first, move.captured, move.pushed,
                                               history.get(move.changes, 0)), reverse=True)

    def quiet(self, alpha, beta, side, depth):
        """Follow captures only, so that the search does not stop in the middle of an exchange."""
        if self.scores[side] >= TO_WIN:
            return WIN
        if self.scores[-side] >= TO_WIN:
            return -WIN
        best = self.value*side
        if best >= beta or not depth:
            return best
        alpha = max(alpha, best)
        for move in captures(self.b, side):
            undo = self.play(move, side)
            score = -self.quiet(-beta, -alpha, -side, depth-1)
            self.undo(move, side, undo)
            best = max(best, score)
            alpha = max(alpha, score)
            if alpha >= beta:
                break
        return best

    def negamax(self, depth, alpha, beta, side, ply):
        if self.scores[side] >= TO_WIN:
            return WIN-ply
        if self.scores[-side] >= TO_WIN:
            return ply-WIN
        if depth <= 0:
            return self.quiet(alpha, beta, side, 4)
        if monotonic() > self.deadline:
            raise TimeUp
        key = self.hash if side == PLAYER else self.hash ^ TURN_HASH
        original, first = alpha, None
        if (entry := self.table.get(key)) is not None:
            known, score, bound, first = entry
            if known >= depth and (bound == 0 or bound == 1 and score >= beta or bound == 2 and score <= alpha):
                return score
        best, choice = -INFINITE, None
        for move in self.order(legal_moves(self.b, side), first):
            undo = self.play(move, side)
            try:
                score = -self.negamax(depth-1, -beta, -alpha, -side, ply+1)
            finally:
                self.undo(move, side, undo)
            if score > best:
                best, choice = score, move
            alpha = max(alpha, score)
            if alpha >= beta:
                self.history[move.changes] = self.history.get(move.changes, 0) + depth*depth
                break
        if choice is None:
            return self.value*side
        self.table[key] = depth, best, 2 if best <= original else 1 if best >= beta else 0, choice
        return best


def choose_move(board, scores, side, level, rng, seen=()):
    """Iterative deepening within the time of the level. Returns the move and the finished depth."""
    moves = legal_moves(board, side)
    if not moves:
        return None, 0
    if rng.random() < level.random_chance:
        return rng.choice(moves), 0
    search = Search(board, scores, level.seconds)
    noise = {move: rng.uniform(-level.noise, level.noise) for move in moves}
    # Noise and repetition change a score after its search, so the window leaves room for both.
    margin = level.noise+REPETITION
    best, finished = moves[0], 0
    for depth in range(1, level.depth+1):
        leader, top = None, -INFINITE
        try:
            for move in search.order(moves, best):
                undo = search.play(move, side)
                try:
                    score = -search.negamax(depth-1, -INFINITE, min(INFINITE, margin-top), -side, 1)
                    repeated = search.hash in seen
                finally:
                    search.undo(move, side, undo)
                score += noise[move] - REPETITION*repeated
                if score > top:
                    leader, top = move, score
        except TimeUp:
            # The previous best move is searched first, so a leader is at least as good.
            return leader or best, finished
        best, finished = leader, depth
        if abs(top) > WIN/2:
            break
    return best, finished


class AbaloneGame:
    def __init__(self, seed, difficulty):
        self.board = starting_board()
        self.scores = {PLAYER: 0, ENGINE: 0}
        self.turn = PLAYER
        self.result = None
        self.last = None
        self.level = LEVELS[difficulty]
        self.rng = Random(seed)
        self.seen = set()

    def play(self, move):
        if self.result is not None or move not in legal_moves(self.board, self.turn):
            return False
        board = list(self.board)
        for cell, value in move.changes:
            board[cell] = value
        self.board = tuple(board)
        self.seen.add(board_hash(board))
        self.last = move
        if move.captured:
            self.scores[self.turn] += 1
            if self.scores[self.turn] == TO_WIN:
                self.result = self.turn
        self.turn = -self.turn
        if self.result is None and not legal_moves(self.board, self.turn):
            self.result = -self.turn
        return True

    def engine_move(self):
        return choose_move(self.board, self.scores, self.turn, self.level, self.rng, self.seen)[0]
