"""Table for Klondike: tap a card and then its new place, or drag it there."""
from .klondike import (COLUMNS, DRAW, FOUNDATIONS, KING, STOCK, WASTE, candidates, deal, finishing_moves,
                       klondike_move, movable, winning_line, won)
from .playing_cards import SUIT_NAMES, SUIT_SIGNS, card_text, rank, suit

INK, MUTED, HELD = "#233a32", "#63736a", "klondike-held"
BACK, BACK_LINE, TABLE, LINE = "#3f7a64", "#8fbba6", "#edf3ec", "#a8bbaf"
ORIGIN, PITCH, WIDTH, HEIGHT = 12, 61, 50, 70
HIDDEN_STEP, OPEN_STEP, FAN = 9, 27, 17
BOTTOM = 545
SUITS_EN = ("clubs", "diamonds", "spades", "hearts")
# Columns of the top row, for the keyboard.
TOP_ROW = {STOCK: 0, WASTE: 1, FOUNDATIONS: 3, FOUNDATIONS+1: 4, FOUNDATIONS+2: 5, FOUNDATIONS+3: 6}


class KlondikeUI:
    def render_klondike(self):
        self.klondike_line = ((), [deal(self.puzzle.view["deck"])])
        self.klondike_press = self.klondike_grip = None
        self.klondike_cursor = None
        self.klondike_tip = None
        self.klondike_planned = []
        self.klondike_finish = self.activity_button(self.discovery_text("Rest ablegen", "Finish"), self.finish_klondike,
                                                    220, 200, 170, height=44, tags=("klondike-finish",))
        for sequence, handler in (("<Button-1>", self.press_klondike), ("<B1-Motion>", self.drag_klondike),
                                  ("<ButtonRelease-1>", self.release_klondike), ("<ButtonCancel-1>", self.cancel_klondike)):
            self.canvas.bind(sequence, handler)
        for sequence, step in (("<Left>", (0, -1)), ("<Right>", (0, 1)), ("<Up>", (-1, 0)), ("<Down>", (1, 0))):
            self.canvas.bind(sequence, lambda event, step=step: self.move_klondike_cursor(*step))
        for sequence in ("<KeyPress-space>", "<Return>"):
            self.canvas.bind(sequence, lambda event: self.press_klondike_cursor())

    def klondike_board(self):
        """The position after all moves so far. Undo and saved games only change the list of moves."""
        moves = tuple(map(tuple, self.activity_state["moves"]))
        known, boards = self.klondike_line
        same = next((i for i, (a, b) in enumerate(zip(known, moves)) if a != b), min(len(known), len(moves)))
        boards = boards[:same+1]
        for move in moves[same:]:
            boards.append(klondike_move(boards[-1], move, self.puzzle.view["draw"]))
        self.klondike_line = moves, boards
        return boards[-1]

    def paint_klondike(self, board, top, suggested):
        self.tabletop_hits = []
        text = self.discovery_text
        self.word_text(16, top-31 if not self.showing_solution else top,
                       text(f"Stapel {len(board.stock)} · Offen {len(board.waste)} · Abgelegt {sum(board.foundations)} / 52",
                            f"Stock {len(board.stock)} · Open {len(board.waste)} · Put away {sum(board.foundations)} / 52"),
                       size=12, bold=True)
        top += 28 if self.showing_solution else -4
        marks = suggested[:2] if suggested else ()
        self.klondike_top = top
        self.paint_klondike_stock(board, top, marks)
        fan = board.waste[-3:]
        if not fan:
            self.klondike_card(ORIGIN+PITCH, top, None, WASTE)
        for i, card in enumerate(fan):
            last = i == len(fan)-1
            self.klondike_card(ORIGIN+PITCH+FAN*i, top, card, WASTE, 1 if last else 0, marked=last and WASTE in marks)
        for color, height in enumerate(board.foundations):
            place = FOUNDATIONS+color
            self.klondike_card(ORIGIN+PITCH*(3+color), top, 13*color+height-1 if height else None, place, 1,
                               label=SUIT_SIGNS[color], marked=place in marks)
        row = top+HEIGHT+16
        for i, (hidden, cards) in enumerate(zip(board.hidden, board.columns)):
            x, y = ORIGIN+PITCH*i, row
            for _ in hidden:
                self.klondike_back(x, y, i)
                y += HIDDEN_STEP
            if not cards:
                self.klondike_card(x, y, None, i, 0, marked=i in marks)
            step = min(OPEN_STEP, (BOTTOM-HEIGHT-y)/max(1, len(cards)-1))
            for offset, card in enumerate(cards):
                amount = len(cards)-offset
                marked = suggested and (suggested[0] == i and amount <= suggested[2] or suggested[1] == i and amount == 1)
                self.klondike_card(x, y+step*offset, card, i, amount, marked=marked)
        self.canvas.itemconfigure("klondike-finish", state="normal" if not self.showing_solution
                                  and finishing_moves(board, self.puzzle.view["draw"]) else "hidden")
        self.canvas.coords("klondike-finish", 220, max(hit[3] for hit in self.tabletop_hits)+42)
        self.canvas.tag_raise(HELD)
        self.draw_klondike_cursor()
        self.canvas.configure(scrollregion=(0, 0, 440, BOTTOM+12))

    def paint_klondike_stock(self, board, top, marks):
        if board.stock:
            self.klondike_back(ORIGIN, top, STOCK, marked=STOCK in marks)
        else:
            self.klondike_card(ORIGIN, top, None, STOCK, 1, label="↻" if board.waste else "", marked=STOCK in marks)

    def klondike_back(self, x, y, place, marked=False):
        tags = ("activity-board", f"klondike-back:{place}")
        self.canvas.create_rectangle(x, y, x+WIDTH, y+HEIGHT, fill=BACK, outline="#a76d19" if marked else "#fffef9",
                                     width=3 if marked else 1, tags=tags)
        self.canvas.create_rectangle(x+5, y+5, x+WIDTH-5, y+HEIGHT-5, fill="", outline=BACK_LINE, tags=tags)
        self.tabletop_hits.append((x, y, x+WIDTH, y+HEIGHT, (place, 1 if place == STOCK else 0)))

    def klondike_card(self, x, y, card, place, amount=0, *, label="", marked=False):
        selected = self.activity_selected
        active = bool(card is not None and selected and selected[0] == place and 0 < amount <= selected[1])
        tags = (f"klondike-place:{place}:{amount}", *((HELD,) if active else ()))
        self.draw_playing_card(x, y, WIDTH, HEIGHT, card, label=label, active=active, marked=marked, tags=tags,
                               text_tags=tags, font_size=15)
        if card is not None:
            self.canvas.create_text(x+WIDTH/2, y+HEIGHT-22, text=SUIT_SIGNS[suit(card)], font=("Helvetica", 21),
                                    fill="#a02d37" if suit(card) % 2 else "#203c40", tags=("activity-board", *tags))
        self.tabletop_hits.append((x, y, x+WIDTH, y+HEIGHT, (place, amount)))

    def klondike_hit(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        return x, y, next((value for a, b, c, d, value in reversed(self.tabletop_hits)
                           if a <= x <= c and b <= y <= d), None)

    def press_klondike(self, event):
        if self.busy or self.showing_solution:
            return
        self.klondike_cursor = None
        self.klondike_press = self.klondike_hit(event)
        self.klondike_grip = None

    def drag_klondike(self, event):
        if self.klondike_press is None:
            return
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        startx, starty, hit = self.klondike_press
        if self.klondike_grip is None:
            if (max(abs(x-startx), abs(y-starty)) < 7 or hit is None or hit[1] < 1
                    or movable(self.klondike_board(), *hit) is None):
                return
            self.activity_selected = hit
            self.paint_activity()
            self.klondike_grip = startx, starty
        gripx, gripy = self.klondike_grip
        zoom = self.canvas.zoom
        self.canvas.move(HELD, (x-gripx)*zoom, (y-gripy)*zoom)
        self.klondike_grip = x, y

    def release_klondike(self, event):
        press, self.klondike_press = self.klondike_press, None
        if press is None:
            return
        if self.klondike_grip is None:
            self.tap_klondike(press[2])
            return
        self.drag_to_klondike(press)

    def drag_to_klondike(self, press):
        """Drop the held cards on the fitting place that they cover most."""
        self.klondike_press = self.klondike_grip = None
        source, amount = self.activity_selected
        a, b, _, _ = self.canvas.bbox(f"klondike-place:{source}:{amount}")
        board, covered = self.klondike_board(), {}
        for left, top, right, bottom, (place, _) in self.tabletop_hits:
            width, height = min(right, a+WIDTH)-max(left, a), min(bottom, b+HEIGHT)-max(top, b)
            if place != source and width > 0 and height > 0:
                # Any foundation takes the card to the one of its suit.
                place = self.klondike_foundation(board) if FOUNDATIONS <= place < STOCK else place
                if place is not None and klondike_move(board, (source, place, amount), self.puzzle.view["draw"]):
                    covered[place] = max(covered.get(place, 0), width*height)
        if covered:
            self.apply_klondike((source, max(covered, key=covered.get), amount))
            return
        self.activity_selected = None
        self.paint_activity()
        self.klondike_status("Die Karte passt dort nicht.", "The card does not fit there.")

    def cancel_klondike(self, event=None):
        self.klondike_press = None
        if self.klondike_grip is not None:
            self.klondike_grip = self.activity_selected = None
            self.paint_activity()

    def klondike_status(self, de, en):
        self.status.configure(text=self.discovery_text(de, en), foreground=INK)

    def klondike_foundation(self, board):
        """The foundation that takes the selected card, if it is a single one."""
        cards = movable(board, *self.activity_selected) if self.activity_selected else None
        if cards and len(cards) == 1 and board.foundations[suit(cards[0])] == rank(cards[0]):
            return FOUNDATIONS+suit(cards[0])
        return None

    def tap_klondike(self, hit):
        old, board = self.activity_selected, self.klondike_board()
        if hit is None:
            self.activity_selected = None
            self.paint_activity()
            return
        place, amount = hit
        if place == STOCK:
            self.activity_selected = None
            if not self.apply_klondike(DRAW):
                self.paint_activity()
                self.klondike_status("Der Stapel ist aufgebraucht.", "The stock is used up.")
            return
        if old:
            target = self.klondike_foundation(board) if FOUNDATIONS <= place < STOCK or place == old[0] and amount == 1 else place
            if target is not None and (place != old[0] or hit == old) and self.apply_klondike((old[0], target, old[1])):
                return
        cards = movable(board, place, amount) if amount else None
        if cards is None and old and place != old[0]:
            self.klondike_status("Der Zug passt hier nicht. Die gewählte Karte bleibt markiert.",
                                 "That move does not fit here. The chosen card stays marked.")
            return
        self.activity_selected = hit if cards and hit != old else None
        self.paint_activity()
        if self.activity_selected:
            self.klondike_status("Tippe auf das Ziel oder noch einmal auf die Karte für den Zielstapel. Ziehen geht auch.",
                                 "Tap the target, or tap the card again for its foundation. You can also drag it.")

    def apply_klondike(self, move):
        if klondike_move(self.klondike_board(), move, self.puzzle.view["draw"]) is None:
            return False
        self.activity_state["moves"].append(move)
        self.activity_selected = None
        self.on_change()
        return True

    def finish_klondike(self):
        moves = None if self.busy or self.showing_solution else finishing_moves(self.klondike_board(), self.puzzle.view["draw"])
        if moves:
            self.activity_state["moves"] += moves
            self.activity_selected = None
            self.on_change()

    def on_klondike_change(self):
        self.paint_activity()
        board = self.klondike_board()
        if won(board):
            self.show_success()
            return
        self.hide_success(reset=True)
        if next(candidates(board, self.puzzle.view["draw"]), None) is None:
            self.klondike_status("Hier geht es nicht weiter. Nimm Züge zurück oder frage nach einem Tipp.",
                                 "There is no way on from here. Undo some moves or ask for a hint.")
        else:
            total = sum(board.foundations)
            self.klondike_status(f"{total} von 52 Karten auf den Zielstapeln.", f"{total} of 52 cards on the foundations.")

    # Keyboard

    def move_klondike_cursor(self, down, right):
        if self.busy or self.showing_solution:
            return "break"
        board = self.klondike_board()
        if self.klondike_cursor is None:
            self.klondike_cursor = STOCK, 1
        else:
            place, amount = self.klondike_cursor
            if place < COLUMNS:
                if right:
                    place, amount = (place+right) % COLUMNS, 1
                elif down < 0 and movable(board, place, amount+1):
                    amount += 1
                elif down > 0:
                    amount = max(1, amount-1)
                else:
                    place, amount = min(TOP_ROW, key=lambda top: abs(TOP_ROW[top]-place)), 1
            elif right:
                order = list(sorted(TOP_ROW, key=TOP_ROW.get))
                place = order[(order.index(place)+right) % len(order)]
            elif down > 0:
                place = TOP_ROW[place]
            self.klondike_cursor = place, amount
        self.draw_klondike_cursor()
        return "break"

    def press_klondike_cursor(self):
        if self.busy or self.showing_solution:
            return "break"
        if self.klondike_cursor is None:
            return self.move_klondike_cursor(0, 0)
        place, amount = self.klondike_cursor
        if place < COLUMNS and not self.klondike_board().columns[place]:
            amount = 0
        self.tap_klondike((place, amount))
        if place < COLUMNS and not movable(self.klondike_board(), place, amount or 1):
            self.klondike_cursor = place, 1
            self.draw_klondike_cursor()
        return "break"

    def draw_klondike_cursor(self):
        self.canvas.delete("klondike-cursor")
        if self.klondike_cursor is None or self.showing_solution:
            return
        place, amount = self.klondike_cursor
        boxes = [box[:4] for box in self.tabletop_hits if box[4][0] == place and (place >= COLUMNS or box[4][1] <= amount)]
        if place == WASTE:
            boxes = boxes[-1:]
        elif place < COLUMNS:
            boxes = [box for box in boxes if box[1] >= boxes[-1][1]-OPEN_STEP*(amount-1)-1]
        if boxes:
            self.canvas.create_rectangle(min(b[0] for b in boxes)-3, min(b[1] for b in boxes)-3, max(b[2] for b in boxes)+3,
                                         max(b[3] for b in boxes)+3, fill="", outline="#17619b", width=3,
                                         tags=("activity-board", "klondike-cursor"))

    # Hints

    def klondike_way(self):
        """Next moves of a winning line, or how many moves to take back before there is one again."""
        moves, draw = tuple(map(tuple, self.activity_state["moves"])), self.puzzle.view["draw"]
        if self.klondike_tip and self.klondike_tip[0] == moves:
            return self.klondike_tip[1:]
        self.klondike_board()
        boards = self.klondike_line[1]
        if not self.klondike_planned:
            position = boards[0]
            for move in self.puzzle.solution.values():
                self.klondike_planned.append((position, move))
                position = klondike_move(position, move, draw)
        line, back = None, 0
        while not line:
            line = winning_line(boards[len(moves)-back], draw, self.klondike_planned)
            if not line:
                back = min(len(moves), 2*back or 1)
        self.klondike_tip = moves, line, back
        return line, back

    def klondike_hint(self):
        text, board = self.discovery_text, self.klondike_board()
        if won(board):
            return text("Alle Karten sind abgelegt.", "Every card has been put away.")
        line, back = self.klondike_way()
        if back:
            if not self.hint_stage:
                return text("Von hier habe ich keinen Weg zum Ziel gefunden. Welcher der letzten Züge hat eine gebrauchte Karte verbaut?",
                            "I found no way to win from here. Which of the last moves has blocked a card you need?")
            return text(f"Nimm {back} {'Zug' if back == 1 else 'Züge'} zurück. Von dort lässt sich die Partie nachweislich gewinnen.",
                        f"Undo {back} {'move' if back == 1 else 'moves'}. From there the game can be won for certain.")
        turns = next(i for i, move in enumerate(line) if move != DRAW)
        source, target, amount = line[turns]
        stocked = bool(board.stock)
        for _ in range(turns):
            board = klondike_move(board, DRAW, self.puzzle.view["draw"])
        name = card_text(movable(board, source, amount)[0])
        if not self.hint_stage:
            if turns:
                self.mark_hint_target("klondike-back" if stocked else "klondike-place", STOCK if stocked else f"{STOCK}:1")
                return text("In den Spalten drängt gerade kein Zug. Achte beim Aufdecken des Stapels auf eine Karte, die passt.",
                            "No move in the columns is urgent. Turn over the stock and watch for a card that fits.")
            self.mark_hint_target(f"klondike-place:{source}", amount)
            return text(f"Vergleiche {name} mit den offenen Enden der Spalten und den Zielstapeln. Was wird dadurch frei?",
                        f"Compare {name} with the ends of the columns and the foundations. What does moving it free?")
        if not turns:
            self.mark_hint_target(f"klondike-place:{source}", amount)
        if target >= FOUNDATIONS:
            color = target-FOUNDATIONS
            where = f"den Zielstapel {SUIT_NAMES[color]}", f"the foundation of {SUITS_EN[color]}"
        elif board.columns[target]:
            last = card_text(board.columns[target][-1])
            where = f"{last} in Spalte {target+1}", f"{last} in column {target+1}"
        else:
            where = f"die leere Spalte {target+1}", f"the empty column {target+1}"
        what = (f"die Folge ab {name}", f"the run from {name}") if amount > 1 else (name, name)
        gain = self.klondike_gain(board, source, target, amount)
        return text((f"Decke {turns}-mal vom Stapel auf. Lege dann " if turns else "Lege ")+f"{what[0]} auf {where[0]}. {gain[0]}",
                    (f"Turn over the stock {turns} {'time' if turns == 1 else 'times'}. Then move " if turns else "Move ")
                    + f"{what[1]} to {where[1]}. {gain[1]}")

    def klondike_gain(self, board, source, target, amount):
        """What the move is good for, in both languages."""
        if source < COLUMNS and amount == len(board.columns[source]):
            if board.hidden[source]:
                return (f"Damit drehst du die nächste verdeckte Karte in Spalte {source+1} um.",
                        f"That turns over the next face-down card in column {source+1}.")
            return f"Damit wird Spalte {source+1} für einen König frei.", f"That clears column {source+1} for a king."
        if source < COLUMNS:
            below = card_text(board.columns[source][-amount-1])
            return f"Damit liegt {below} frei.", f"That uncovers {below}."
        if target >= FOUNDATIONS:
            return "Darauf kann die nächste Karte dieser Farbe folgen.", "The next card of this suit can follow."
        if rank(movable(board, source)[0]) == KING:
            return "Dort kannst du eine neue Folge beginnen.", "You can start a new run there."
        return "Dort kann danach die nächste kleinere Karte anliegen.", "The next lower card can then be placed on it."
