"""Klondike rules, a search for winning lines and verified, seed-based deals.

Places are numbered: 0 to 6 the columns, 7 the open pile, 8 to 11 the foundations and 12 the stock.
A move is a source, a target and the number of cards. Turning over the stock is the move DRAW.
"""
from heapq import heappop, heappush
from itertools import count
import random
from typing import NamedTuple

from .freecell import fits, ordered
from .playing_cards import DECK, rank, suit
from .puzzle import Puzzle
from .solver import Model

TITLE = "Klondike-Solitär"
COLUMNS, WASTE, FOUNDATIONS, STOCK = 7, 7, 8, 12
DRAW = STOCK, WASTE, 1
KING = 12
# Cards turned over at once.
DRAWS = {"mittel": 1, "schwer": 3}


class Klondike(NamedTuple):
    hidden: tuple[tuple[int, ...], ...]
    columns: tuple[tuple[int, ...], ...]
    # The last card of the stock is turned over next, the last card of the open pile is playable.
    stock: tuple[int, ...]
    waste: tuple[int, ...]
    foundations: tuple[int, ...]


def deal(deck):
    """Column n gets n face-down cards and one open card. The rest is the stock."""
    hidden, columns, used = [], [], 0
    for i in range(COLUMNS):
        hidden.append(tuple(deck[used:used+i]))
        columns.append((deck[used+i],))
        used += i+1
    return Klondike(tuple(hidden), tuple(columns), tuple(deck[used:]), (), (0,) * 4)


def turn_stock(state, draw):
    if state.stock:
        left = max(0, len(state.stock)-draw)
        return state._replace(stock=state.stock[:left], waste=state.waste+state.stock[left:][::-1])
    if state.waste:
        return state._replace(stock=state.waste[::-1], waste=())
    return None


def movable(state, source, amount=1):
    """The cards that would leave a place, or None."""
    if source < COLUMNS:
        cards = state.columns[source][-amount:]
        return cards if 1 <= amount <= len(state.columns[source]) and ordered(cards) else None
    if amount != 1:
        return None
    if source == WASTE:
        return state.waste[-1:] or None
    if FOUNDATIONS <= source < STOCK and state.foundations[source-FOUNDATIONS]:
        return (13*(source-FOUNDATIONS)+state.foundations[source-FOUNDATIONS]-1,)
    return None


def klondike_move(state, move, draw):
    source, target, amount = move
    if source == STOCK:
        return turn_stock(state, draw) if tuple(move) == DRAW else None
    cards = movable(state, source, amount)
    if cards is None or source == target or not (0 <= target < COLUMNS or FOUNDATIONS <= target < STOCK):
        return None
    hidden, columns, foundations = map(list, (state.hidden, state.columns, state.foundations))
    waste = state.waste
    if target < COLUMNS:
        if not (fits(cards[0], columns[target][-1]) if columns[target] else rank(cards[0]) == KING):
            return None
        columns[target] += cards
    else:
        if amount != 1 or suit(cards[0]) != target-FOUNDATIONS or rank(cards[0]) != foundations[target-FOUNDATIONS]:
            return None
        foundations[target-FOUNDATIONS] += 1
    if source < COLUMNS:
        columns[source] = columns[source][:-amount]
        if not columns[source] and hidden[source]:
            columns[source], hidden[source] = hidden[source][-1:], hidden[source][:-1]
    elif source == WASTE:
        waste = waste[:-1]
    else:
        foundations[source-FOUNDATIONS] -= 1
    return Klondike(tuple(hidden), tuple(columns), state.stock, waste, tuple(foundations))


def won(state):
    return sum(state.foundations) == 52


def talon(state, draw):
    """States after turning over the stock, until every card of one full round has been on top."""
    reached, seen = [], set()
    for turns in range(2*(len(state.stock)+len(state.waste))+2):
        if state is None or (state.stock, state.waste) in seen:
            break
        seen.add((state.stock, state.waste))
        if state.waste:
            reached.append((turns, state))
        state = turn_stock(state, draw)
    return reached


def safe(state, card):
    """No other card can still need this one as a place to land."""
    value = rank(card)
    return value <= 1 or all(state.foundations[color] >= value for color in range(4) if (color ^ suit(card)) & 1)


def tidy(state, draw):
    """Put cards away that no column needs any more. From the open pile this could change the order of three."""
    moves = []
    while True:
        for source, cards in enumerate(state.columns):
            if cards and state.foundations[suit(cards[-1])] == rank(cards[-1]) and safe(state, cards[-1]):
                move = source, FOUNDATIONS+suit(cards[-1]), 1
                state = klondike_move(state, move, draw)
                moves.append(move)
                break
        else:
            return state, moves


def candidates(state, draw):
    """Sensible moves as lists, since a card of the stock first has to be turned over."""
    empty = next((i for i, cards in enumerate(state.columns) if not cards), None)
    for source, cards in enumerate(state.columns):
        if not cards:
            continue
        if state.foundations[suit(cards[-1])] == rank(cards[-1]):
            yield [(source, FOUNDATIONS+suit(cards[-1]), 1)]
        for amount in range(1, len(cards)+1):
            whole = amount == len(cards)
            below = None if whole else cards[-amount-1]
            # Splitting a run only helps when the card below can be put away.
            if not whole and state.foundations[suit(below)] != rank(below):
                continue
            for target, others in enumerate(state.columns):
                if target != source and others and fits(cards[-amount], others[-1]):
                    yield [(source, target, amount)]
            if whole and empty is not None and rank(cards[0]) == KING and state.hidden[source]:
                yield [(source, empty, amount)]
    offered = set()
    for turns, reached in talon(state, draw):
        card = reached.waste[-1]
        if card in offered:
            continue
        offered.add(card)
        opening = [DRAW]*turns
        if state.foundations[suit(card)] == rank(card):
            yield opening+[(WASTE, FOUNDATIONS+suit(card), 1)]
        for target, others in enumerate(state.columns):
            if fits(card, others[-1]) if others else target == empty and rank(card) == KING:
                yield opening+[(WASTE, target, 1)]


def priority(state):
    buried = sum(map(len, state.hidden))
    blocked = sum(len(cards)-i-1 for cards in state.hidden for i, card in enumerate(cards)
                  if rank(card) <= min(state.foundations)+1)
    return 6*buried - 5*sum(state.foundations) + 2*blocked + (len(state.stock)+len(state.waste))


def state_key(state):
    return tuple(sorted(zip(state.hidden, state.columns))), state.stock, state.waste, state.foundations


def search(state, draw, limit):
    """A winning line, or None when `limit` positions were not enough. Knows the face-down cards."""
    state, forced = tidy(state, draw)
    ids = count()
    queue = [(priority(state), next(ids), state, tuple(forced))]
    visited = {state_key(state)}
    for _ in range(limit):
        if not queue:
            return None
        _, _, state, path = heappop(queue)
        if won(state):
            return path
        for moves in candidates(state, draw):
            following = state
            for move in moves:
                following = klondike_move(following, move, draw)
            following, forced = tidy(following, draw)
            key = state_key(following)
            if key in visited:
                continue
            visited.add(key)
            line = (*path, *moves, *forced)
            heappush(queue, (priority(following)+.1*len(line), next(ids), following, line))
    return None


def winning_line(state, draw, planned, limit=1500):
    """Moves that win from here. `planned` holds the stored line as pairs of a position and its next move.

    A player who only turned over the stock differently can still join that line.
    """
    best = None
    for i, (position, _) in enumerate(planned):
        if (position.hidden, position.columns, position.foundations) != (state.hidden, state.columns, state.foundations):
            continue
        turned = state
        for turns in range(2*(len(state.stock)+len(state.waste))+3):
            if turned == position:
                line = [DRAW]*turns+[move for _, move in planned[i:]]
                if best is None or len(line) < len(best):
                    best = line
                break
            turned = turn_stock(turned, draw)
            if turned is None:
                break
    return best or search(state, draw, limit)


def finishing_moves(state, draw):
    """Once every card is open, putting cards away and turning over the stock is all that is left."""
    if any(state.hidden):
        return None
    moves, waited = [], 0
    while not won(state):
        for source in range(COLUMNS+1):
            cards = movable(state, source)
            if cards and state.foundations[suit(cards[0])] == rank(cards[0]):
                move, waited = (source, FOUNDATIONS+suit(cards[0]), 1), 0
                break
        else:
            move, waited = DRAW, waited+1
        state = klondike_move(state, move, draw)
        # A full round of the stock without a fitting card.
        if state is None or waited > len(state.stock)+len(state.waste)+1:
            return None
        moves.append(move)
    return moves


def klondike(seed, difficulty):
    rng, draw = random.Random(seed), DRAWS[difficulty]
    while True:
        deck = rng.sample(DECK, 52)
        moves = search(deal(deck), draw, 1500)
        if moves:
            break
    state = deal(deck)
    for move in moves:
        state = klondike_move(state, move, draw)
    if not won(state):
        raise ValueError("Ein Klondike-Räumweg ist unvollständig.")
    rules = ("Lege alle Karten auf die vier Zielstapel, je Farbe vom Ass bis zum König. "
             "In den Spalten stapelst du absteigend und abwechselnd rot und schwarz, auch ganze Folgen auf einmal. "
             "Auf eine leere Spalte darf nur ein König. "
             f"Ein Klick auf den Stapel deckt {draw} {'Karte' if draw == 1 else 'Karten'} auf, spielbar ist die oberste. "
             "Ist der Stapel leer, drehst du ihn mit einem Klick wieder um.")
    return Puzzle("klondike", TITLE, rules, Model({}, []), dict(enumerate(moves)), {},
                  dict(kind="activity", mode="klondike", deck=deck, draw=draw), seed, difficulty,
                  analysis=dict(solution_verified=True))
