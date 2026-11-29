"""Rules and bounded engines for the deterministic two-player board games."""
from collections import deque
from functools import lru_cache
from math import log, sqrt
from random import Random
from typing import NamedTuple

TITLES = {
    "quoridor": "Quoridor",
    "amazons": "Game of the Amazons",
    "reversi": "Reversi",
    "hex": "Hex",
}
RULES = {
    "quoridor": ("Erreiche mit deiner Figur die obere Brettkante. Wähle pro Zug ein Zielfeld oder eine Mauer. "
                 "Wähle beim Mauerbau die Ausrichtung und tippe auf einen markierten Kreuzungspunkt. "
                 "Beide Seiten haben zehn Mauern und müssen immer einen Weg zum Ziel behalten. "
                 "Eine benachbarte Figur darf übersprungen werden. Versperrt eine Mauer den Sprung, "
                 "darfst du seitlich an der Figur vorbeiziehen."),
    "amazons": ("Auf dem 6 × 6 Brett hat jede Seite zwei Amazonen. Ziehe eine eigene Amazone wie eine Dame im Schach. Schieße anschließend "
                "vom Zielfeld aus einen Pfeil entlang einer Damenlinie. Das getroffene Feld ist dauerhaft "
                "gesperrt. Wer keinen vollständigen Zug mehr ausführen kann, verliert."),
    "reversi": ("Schwarz beginnt. Setze einen Stein auf ein freies Feld und schließe mindestens einen gegnerischen Stein "
                "zwischen dem neuen und einem eigenen Stein ein. In allen waagerechten, senkrechten und diagonalen Linien "
                "werden sämtliche eingeschlossenen Steine umgedreht. Wer keinen gültigen Zug hat, passt. "
                "Sobald beide Seiten keinen Zug haben, gewinnt die Seite mit mehr Steinen. Bei Gleichstand endet die Partie remis."),
    "hex": ("Setze pro Zug einen Stein auf ein freies Sechseck. Verbinde mit einer durchgehenden Kette "
            "deiner Steine die blaue obere und untere Brettkante. Die Engine verbindet die roten Seitenkanten. "
            "Es gibt kein Remis."),
}
SIZES = {"quoridor": 9, "amazons": 6, "reversi": 8, "hex": 11}
EMPTY, BLOCK = -1, 2
ORTHOGONAL = ((-1, 0), (0, -1), (1, 0), (0, 1))
EIGHT = tuple((r, c) for r in (-1, 0, 1) for c in (-1, 0, 1) if r or c)
HEX = ORTHOGONAL + ((-1, 1), (1, -1))


def set_cell(board, index, value):
    return board[:index] + (value,) + board[index+1:]


def neighbor(size, pos, dr, dc):
    row, col = divmod(pos, size)
    row, col = row+dr, col+dc
    return row*size+col if 0 <= row < size and 0 <= col < size else None


@lru_cache(maxsize=16)
def rays(size):
    all_rays = []
    for cell in range(size*size):
        lines = []
        for dr, dc in EIGHT:
            path = []
            pos = neighbor(size, cell, dr, dc)
            while pos is not None:
                path.append(pos)
                pos = neighbor(size, pos, dr, dc)
            lines.append(tuple(path))
        all_rays.append(tuple(lines))
    return tuple(all_rays)


class QuoridorState(NamedTuple):
    pawns: tuple[int, int]
    walls: frozenset
    reserves: tuple[int, int]


def between(size, pos, other):
    row, col = divmod(min(pos, other), size)
    if abs(pos-other) == size:
        return (0, row, col), (0, row, col-1)
    return (1, row, col), (1, row-1, col)


@lru_cache(maxsize=2048)
def quoridor_links(walls):
    size = SIZES["quoridor"]
    return tuple(tuple(other for dr, dc in ORTHOGONAL
                       if (other := neighbor(size, i, dr, dc)) is not None
                       and walls.isdisjoint(between(size, i, other))) for i in range(size*size))


@lru_cache(maxsize=4096)
def quoridor_distance(walls, start, player):
    links = quoridor_links(walls)
    target = 0 if player == 0 else 8
    todo = deque([(start, 0)])
    seen = {start}
    while todo:
        cell, distance = todo.popleft()
        if cell//9 == target:
            return distance
        for other in links[cell]:
            if other not in seen:
                seen.add(other)
                todo.append((other, distance+1))
    return 99


def pawn_moves(state, player):
    own, opponent = state.pawns[player], state.pawns[1-player]
    links = quoridor_links(state.walls)
    for adjacent in links[own]:
        if adjacent != opponent:
            yield adjacent
            continue
        ahead = 2*opponent-own
        row, col = divmod(opponent, 9)
        arow, acol = divmod(own, 9)
        if 0 <= row+(row-arow) < 9 and 0 <= col+(col-acol) < 9 and ahead in links[opponent]:
            yield ahead
        else:
            yield from (cell for cell in links[opponent] if cell != own)


def legal_wall(state, player, wall):
    orientation, row, col = wall
    if not state.reserves[player] or orientation not in (0, 1) or not (0 <= row < 8 and 0 <= col < 8):
        return False
    dr, dc = (0, 1) if orientation == 0 else (1, 0)
    if not state.walls.isdisjoint(((1-orientation, row, col), wall,
                                   (orientation, row-dr, col-dc), (orientation, row+dr, col+dc))):
        return False
    walls = state.walls | {wall}
    return all(quoridor_distance(walls, start, side) < 99 for side, start in enumerate(state.pawns))


def reversi_flips(board, pos, player):
    if board[pos] != EMPTY:
        return []
    flips = []
    for ray in rays(8)[pos]:
        end = 0
        while end < len(ray) and board[ray[end]] == 1-player:
            end += 1
        if end and end < len(ray) and board[ray[end]] == player:
            flips.extend(ray[:end])
    return flips


def queen_targets(board, pos):
    size = SIZES["amazons"]
    for ray in rays(size)[pos]:
        for other in ray:
            if board[other] != EMPTY:
                break
            yield other


def hex_distance(board, player):
    """Minimum empty cells on a connecting path, or infinity if sealed."""
    n = SIZES["hex"]
    costs = [n*n+1] * (n*n)
    todo = deque()
    starts = range(n) if player == 0 else range(0, n*n, n)
    for i in starts:
        if board[i] != 1-player:
            costs[i] = int(board[i] == EMPTY)
            (todo.append if costs[i] else todo.appendleft)(i)
    while todo:
        pos = todo.popleft()
        for dr, dc in HEX:
            other = neighbor(n, pos, dr, dc)
            if other is None or board[other] == 1-player:
                continue
            cost = costs[pos] + (board[other] == EMPTY)
            if cost < costs[other]:
                costs[other] = cost
                (todo.append if board[other] == EMPTY else todo.appendleft)(other)
    goals = range(n*(n-1), n*n) if player == 0 else range(n-1, n*n, n)
    return min(costs[i] for i in goals)


def hex_won(board, player, last=None):
    n = SIZES["hex"]
    # On the full rollout board, one search from the first edge suffices.
    if last is None:
        edge = range(n) if player == 0 else range(0, n*n, n)
        todo = [pos for pos in edge if board[pos] == player]
    else:
        todo = [last]
    seen = set(todo)
    first = last is None
    second = False
    while todo:
        pos = todo.pop()
        axis = pos//n if player == 0 else pos % n
        first |= axis == 0
        second |= axis == n-1
        if first and second:
            return True
        for dr, dc in HEX:
            other = neighbor(n, pos, dr, dc)
            if other is not None and other not in seen and board[other] == player:
                seen.add(other)
                todo.append(other)
    return False


class StrategyGame:
    def __init__(self, variant, seed, difficulty):
        self.variant = variant
        self.size = SIZES[variant]
        self.rng = Random(seed)
        self.hard = difficulty == "schwer"
        self.turn = 0
        self.result = None
        self.passes = 0
        self.last = None
        n = self.size
        board = [EMPTY] * (n*n)
        if variant == "quoridor":
            self.board = QuoridorState((76, 4), frozenset(), (10, 10))
            return
        if variant == "reversi":
            board[27], board[28], board[35], board[36] = 1, 0, 0, 1
        elif variant == "amazons":
            for pos in (1, n-2):
                board[pos], board[n*n-1-pos] = 1, 0
        self.board = tuple(board)

    def play(self, move):
        if self.result is not None:
            return False
        board, player = self.board, self.turn
        if self.variant == "quoridor":
            if isinstance(move, tuple):
                legal = len(move) == 3 and all(type(i) is int for i in move) and legal_wall(board, player, move)
            else:
                legal = type(move) is int and move in pawn_moves(board, player)
            if not legal:
                return False
            following = quoridor_apply(board, player, move)
            if following.pawns[player]//9 == (0 if player == 0 else 8):
                self.result = player
        elif self.variant == "amazons":
            if not isinstance(move, tuple) or len(move) != 3 or not all(type(i) is int and 0 <= i < len(board) for i in move):
                return False
            source, destination, arrow = move
            if board[source] != player or destination not in queen_targets(board, source):
                return False
            moved = set_cell(set_cell(board, source, EMPTY), destination, player)
            if arrow not in queen_targets(moved, destination):
                return False
            following = set_cell(moved, arrow, BLOCK)
            if not amazon_slides(following, 1-player):
                self.result = player
        elif self.variant == "hex":
            if type(move) is not int or not 0 <= move < len(board) or board[move] != EMPTY:
                return False
            following = set_cell(board, move, player)
            if hex_won(following, player, move):
                self.result = player
        else:
            if type(move) is not int or not 0 <= move < len(board):
                return False
            flips = reversi_flips(board, move, player)
            if not flips:
                return False
            following = reversi_apply(board, player, move, flips)
        self.board, self.turn, self.last = following, 1-player, move
        self.passes = 0
        if self.variant == "reversi" and not reversi_moves(following, self.turn):
            self.passes = 1
            self.turn = player
            if not reversi_moves(following, self.turn):
                a, b = following.count(0), following.count(1)
                self.result = "draw" if a == b else int(b > a)
        return True


def quoridor_apply(board, player, move):
    if isinstance(move, tuple):
        reserves = set_cell(board.reserves, player, board.reserves[player]-1)
        return QuoridorState(board.pawns, board.walls | {move}, reserves)
    return QuoridorState(set_cell(board.pawns, player, move), board.walls, board.reserves)


def quoridor_score(board, player):
    own = quoridor_distance(board.walls, board.pawns[player], player)
    enemy = quoridor_distance(board.walls, board.pawns[1-player], 1-player)
    if own == 0 or enemy == 0:
        return 1000 if own == 0 else -1000
    return 7*(enemy-own) + 1.25*(board.reserves[player]-board.reserves[1-player])


def quoridor_choices(board, player, breadth):
    actions = list(pawn_moves(board, player))
    if board.reserves[player]:
        row, col = divmod(board.pawns[1-player], 9)
        direction = 1 if player == 0 else -1
        rows = sorted({row+j*direction for j in range(-1, 3)} & set(range(8)))
        cols = sorted(set(range(col-2, col+2)) & set(range(8)))
        actions.extend(wall for r in rows for c in cols for axis in range(2)
                       if legal_wall(board, player, wall := (axis, r, c)))
    boards = [(action, quoridor_apply(board, player, action)) for action in actions]
    scored = [(quoridor_score(next_board, player), action, next_board) for action, next_board in boards]
    scored.sort(key=lambda candidate: candidate[0], reverse=True)
    return scored[:breadth]


def quoridor_ai(board, player, hard):
    options = quoridor_choices(board, player, 6 if hard else 3)
    def score(candidate):
        value, _, state = candidate
        if value == 1000:
            return value
        replies = quoridor_choices(state, 1-player, 4 if hard else 1)
        if not hard or replies[0][0] == 1000:
            return -replies[0][0]
        return min(quoridor_choices(reply[2], player, 1)[0][0] for reply in replies)
    return max(options, key=score)[1]


def reversi_moves(board, player):
    return [(pos, flipped) for pos, value in enumerate(board)
            if value == EMPTY and (flipped := reversi_flips(board, pos, player))]


def reversi_apply(board, player, pos, flips):
    result = list(board)
    for cell in (pos, *flips):
        result[cell] = player
    return tuple(result)


def reversi_ai(board, player, hard):
    corners = (0, 7, 56, 63)
    near_corner = ((1, 8, 9), (6, 14, 15), (48, 49, 57), (54, 55, 62))
    def weight(state, side):
        score = 18*sum(state[p] == side for p in corners)
        score -= 6*sum(state[p] == side for c, group in zip(corners, near_corner) if state[c] == EMPTY for p in group)
        score += state.count(side) * (2 if state.count(EMPTY) < 14 else .25)
        return score
    def search(state, side, depth, alpha, beta, passed=False):
        moves = reversi_moves(state, side)
        if not moves:
            if passed:
                diff = state.count(side)-state.count(1-side)
                return diff*100
            return -search(state, 1-side, depth, -beta, -alpha, True)
        if not depth:
            return weight(state, side)-weight(state, 1-side) + 2.5*(len(moves)-len(reversi_moves(state, 1-side)))
        for pos, flips in sorted(moves, key=lambda move: move[0] not in corners):
            alpha = max(alpha, -search(reversi_apply(state, side, pos, flips), 1-side, depth-1, -beta, -alpha))
            if alpha >= beta:
                break
        return alpha
    depth = 3 if hard else 1
    best = -10000
    choice = None
    for pos, flips in sorted(reversi_moves(board, player), key=lambda move: move[0] not in corners):
        value = -search(reversi_apply(board, player, pos, flips), 1-player, depth, -10000, -best)
        if value > best:
            best, choice = value, pos
    return choice


def amazon_slides(board, side):
    return [(source, dest) for source, piece in enumerate(board) if piece == side
            for dest in queen_targets(board, source)]


def amazon_sample(board, player, rng, count):
    slides = amazon_slides(board, player)
    if not slides:
        return ()
    result = {}
    for _ in range(count*2):
        source, target = rng.choice(slides)
        moved = set_cell(set_cell(board, source, EMPTY), target, player)
        arrow = rng.choice(tuple(queen_targets(moved, target)))
        result[(source, target, arrow)] = set_cell(moved, arrow, BLOCK)
        if len(result) == count:
            break
    return tuple(result.items())


def mcts(board, player, options, rollout, rng, simulations, breadth):
    """UCT search with a bounded sampled branching factor and playout budget."""
    class Node:
        def __init__(self, state, side, parent=None):
            self.state, self.side, self.parent = state, side, parent
            self.children = []
            self.pending = None
            self.visits = 0
            self.wins = 0.

    root = Node(board, player)
    for _ in range(simulations):
        node = root
        while True:
            if node.pending is None:
                node.pending = list(options(node.state, node.side, breadth if node is root else 4))
                rng.shuffle(node.pending)
            if node.pending:
                move, following = node.pending.pop()
                child = Node(following, 1-node.side, node)
                node.children.append((move, child))
                node = child
                break
            if not node.children:
                break
            _, node = max(node.children, key=lambda item:
                          (item[1].wins if node.side == player else item[1].visits-item[1].wins)
                          / item[1].visits + 1.35*sqrt(log(node.visits)/item[1].visits))
        score = rollout(node.state, node.side, player)
        while node is not None:
            node.visits += 1
            node.wins += score
            node = node.parent
    return max(root.children, key=lambda item: (item[1].visits, item[1].wins/item[1].visits))[0]


def amazons_ai(board, player, rng, hard):
    def options(state, side, count):
        return amazon_sample(state, side, rng, count)

    def rollout(state, side, root):
        for _ in range(13 if hard else 8):
            moves = amazon_sample(state, side, rng, 1)
            if not moves:
                return float(side != root)
            _, state = moves[0]
            side = 1-side
        a, b = len(amazon_slides(state, root)), len(amazon_slides(state, 1-root))
        if not (a and b):
            return float(bool(a))
        return .5 + (a-b)/(2*(a+b))
    return mcts(board, player, options, rollout, rng, 84 if hard else 36, 14 if hard else 9)


def hex_ai(board, player, rng, hard):
    free = [i for i, value in enumerate(board) if value == EMPTY]
    for side in (player, 1-player):
        if board.count(side) < SIZES["hex"]-1:
            continue
        for move in free:
            if hex_won(set_cell(board, move, side), side, move):
                return move
    def options(state, side, count):
        if hex_won(state, 1-side):
            return ()
        empty = [i for i, value in enumerate(state) if value == EMPTY]
        pool = rng.sample(empty, min(len(empty), count*2))
        if state is board:
            # Search promising starting moves first, using connection distances for both sides.
            pool = sorted(empty, key=lambda i: (hex_distance(set_cell(state, i, side), side)
                           - hex_distance(set_cell(state, i, side), 1-side), abs(i//11-5)+abs(i%11-5)))[:count]
        return [(move, set_cell(state, move, side)) for move in pool[:count]]

    def rollout(state, side, root):
        free = [i for i, value in enumerate(state) if value == EMPTY]
        rng.shuffle(free)
        result = list(state)
        for pos in free:
            result[pos] = side
            side = 1-side
        return float(hex_won(result, root))
    return mcts(board, player, options, rollout, rng, 100 if hard else 42, 16 if hard else 10)


def engine_move(game):
    board, side, hard = game.board, game.turn, game.hard
    if game.variant == "reversi":
        return reversi_ai(board, side, hard)
    if game.variant == "quoridor":
        return quoridor_ai(board, side, hard)
    if game.variant == "amazons":
        return amazons_ai(board, side, game.rng, hard)
    return hex_ai(board, side, game.rng, hard)
