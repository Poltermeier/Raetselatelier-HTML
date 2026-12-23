"""Play a Stockfish match and review each half-move after the result."""
from tkinter import ttk

from .puzzle import Puzzle
from .solver import Model

CHESS_ELOS = (1320, 1500, 1750, 2000, 2250, 2500, 2750, 3000)
INK, MUTED = "#233a32", "#63736a"
MATCH_NAV = (("Anfang", "first"), ("Zurück", "previous"), ("Weiter", "next"), ("Ende", "last"))


class ChessGameUI:
    def start_chess_match(self):
        if self.busy or not self.chess_available():
            return
        elo = int(self.chess_elo.get())
        white = self.chess_color.get() == "Weiß"
        puzzle = Puzzle("schach", "Schach", "", Model({}, []), {}, {},
                        {"kind": "chess-match", "elo": elo, "white": white}, 0, "mittel")
        self.load_puzzle(puzzle)

    def chess_match_meta(self):
        view = self.puzzle.view
        return f"Du spielst {'Weiß' if view['white'] else 'Schwarz'} · Stockfish {view['elo']} Elo"

    def render_chess_match(self):
        from .chess_game import ChessGame

        view = self.puzzle.view
        self.chess_match = ChessGame(view["elo"], view["white"])
        self.chess_geometry = 24, 110, 49
        self.chess_match_bottom = 110+8*49
        self.chess_white_bottom = view["white"]
        self.chess_selected = None
        self.chess_review_index = None
        self.chess_variation_ply = None
        self.chess_reviews = {}
        self.chess_match_error = ""
        self.ensure_chess_images()
        self.activity_controls = []
        self.setup_chess_annotations(24,49,self.chess_xy)
        controls_y = self.chess_match_bottom+45
        self.chess_match_buttons = {
            "resign": self.match_button("resign", "Aufgeben", self.resign_chess_match, 83, controls_y, 119, style="TButton"),
            "draw": self.match_button("draw", "Remis beanspruchen", self.claim_chess_match_draw, 250, controls_y, 188, style="TButton"),
            "review": self.match_button("review", "Partie analysieren", self.start_chess_review, 111, controls_y, 174),
            "retry": self.match_button("retry", "Erneut versuchen", self.request_current_chess, 232, controls_y+59, 174),
        }
        for index, (text, action) in enumerate(MATCH_NAV):
            self.chess_match_buttons[action] = self.match_button(
                action, text, lambda action=action: self.navigate_chess_review(action), 69+index*99, controls_y, 89, style="TButton")
        self.chess_history_select = ttk.Combobox(self.canvas, state="readonly")
        self.extra_widgets.append(self.chess_history_select)
        self.chess_history_select.bind("<<ComboboxSelected>>", self.select_chess_history)
        self.canvas.create_window(230, self.chess_match_bottom+183, window=self.chess_history_select,
                                  width=400, height=42, tags=("chess-match-history",))
        self.chess_line_buttons = {}
        for x, name, label, action in (
            (88, "line-back", "← Variante", lambda: self.step_chess_variation(-1)),
            (222, "played", "Partiezug", self.show_chess_played),
            (355, "line-next", "Variante →", lambda: self.step_chess_variation(1)),
        ):
            self.chess_line_buttons[name] = self.match_button(name, label, action, x, self.chess_match_bottom+235,
                                                              126, style="TButton")
        self.canvas.bind("<Left>", lambda event: self.keyboard_chess_history("previous"))
        self.canvas.bind("<Right>", lambda event: self.keyboard_chess_history("next"))
        self.canvas.configure(cursor="hand2")
        self.canvas.bind("<Button-1>", self.click_chess_match)
        self.request_current_chess()

    def match_button(self, action, *args, **options):
        return self.activity_button(*args, tags=(f"chess-match-{action}",), **options)

    def cancel_chess_match_request(self):
        job = getattr(self, "chess_match_job", None)
        if job is not None:
            self.root.after_cancel(job)
        self.chess_match_job = None
        future = getattr(self, "chess_match_future", None)
        if future is not None:
            future.cancel()
        self.chess_match_future = None

    def submit_chess_request(self, kind, board, argument):
        from .chess_game import native_chess_request

        return self.pool.submit(native_chess_request, kind, board, argument)

    def request_current_chess(self):
        if self.busy or self.chess_match_future is not None:
            return
        game = self.chess_match
        self.chess_match_error = ""
        index = self.chess_review_index
        if index is not None and index not in self.chess_reviews:
            kind, board, argument = "review", game.position_before(index), game.board.move_stack[index]
        elif not game.result and game.board.turn != game.player:
            kind, board, argument = "play", game.board.copy(), game.elo
        else:
            self.paint_chess_match()
            return
        future = self.submit_chess_request(kind, board, argument)
        self.chess_match_future = future
        self.chess_match_job = self.root.after(50, lambda: self.poll_chess_match(future, index))
        self.paint_chess_match()

    def poll_chess_match(self, future, index):
        import chess

        if future is not self.chess_match_future:
            return
        if self.busy or not future.done():
            self.chess_match_job = self.root.after(50, lambda: self.poll_chess_match(future, index))
            return
        self.chess_match_job = self.chess_match_future = None
        try:
            result = future.result()
            if index is None:
                if not self.chess_match.play(chess.Move.from_uci(result)):
                    raise ValueError("Ungültiger Engine-Zug")
                self.clear_chess_annotations()
            else:
                self.chess_reviews[index] = result
        except Exception:
            self.chess_match_error = "Stockfish hat keinen Zug oder keine Bewertung geliefert."
        self.paint_chess_match()

    def click_chess_match(self, event):
        game = self.chess_match
        if self.busy:
            return
        square = self.chess_square_at(event)
        if square is None or self.handle_chess_annotation(square,event.state):
            return
        if game.result or game.board.turn != game.player:
            return
        if self.choose_chess_square(game.board, square, self.play_chess_match_move, event):
            self.paint_chess_match()

    def play_chess_match_move(self, uci):
        import chess

        game = self.chess_match
        if not self.busy and game.board.turn == game.player and game.play(chess.Move.from_uci(uci)):
            self.chess_selected = None
            self.clear_chess_annotations()
            self.request_current_chess()

    def confirm_chess_resignation(self, callback):
        from tkinter import messagebox

        if messagebox.askyesno("Aufgeben", "Möchtest du diese Partie aufgeben?", parent=self.root):
            callback()

    def resign_chess_match(self):
        if self.busy or self.chess_match.result:
            return
        game = self.chess_match

        def resign():
            if (self.puzzle is not None and self.puzzle.view["kind"] == "chess-match"
                    and self.chess_match is game and not game.result):
                self.cancel_chess_match_request()
                game.resign()
                self.chess_selected = None
                self.chess_match_error = ""
                self.close_chess_menu()
                self.paint_chess_match()

        self.confirm_chess_resignation(resign)

    def claim_chess_match_draw(self):
        self.chess_match.claim_draw()
        self.chess_selected = None
        self.paint_chess_match()

    def start_chess_review(self):
        if self.chess_match.result and self.chess_match.board.move_stack:
            from .chess_explanations import san
            import chess

            board = chess.Board()
            history = []
            for move in self.chess_match.board.move_stack:
                number = f"{board.fullmove_number}{'.' if board.turn else '…'}"
                history.append(f"{number} {san(board, move)}")
                board.push(move)
            self.chess_history_select.configure(values=history)
            self.navigate_chess_review("first")

    def select_chess_history(self, event=None):
        index = self.chess_history_select.current()
        if index >= 0:
            self.set_chess_review_index(index)

    def keyboard_chess_history(self, direction):
        if self.chess_review_index is not None:
            self.navigate_chess_review(direction)
        return "break"

    def navigate_chess_review(self, action):
        if self.busy:
            return
        current = self.chess_review_index or 0
        last = len(self.chess_match.board.move_stack) - 1
        index = {"first": 0, "previous": max(0, current-1),
                 "next": min(last, current+1), "last": last}[action]
        if index != self.chess_review_index:
            self.set_chess_review_index(index)

    def set_chess_review_index(self, index):
        if self.busy or not self.chess_match.result:
            return
        self.chess_review_index = index
        self.chess_history_select.current(index)
        self.chess_variation_ply = None
        self.clear_chess_annotations()
        self.cancel_chess_match_request()
        self.request_current_chess()

    def step_chess_variation(self, step):
        review = self.chess_reviews.get(self.chess_review_index)
        if self.busy or not review:
            return
        self.chess_variation_ply = max(0, min(len(review.variation), (self.chess_variation_ply or 0) + step))
        self.clear_chess_annotations()
        self.paint_chess_match()

    def show_chess_played(self):
        if not self.busy:
            self.chess_variation_ply = None
            self.clear_chess_annotations()
            self.paint_chess_match()

    def paint_chess_match(self):
        import chess
        from .chess_explanations import san
        from .chess_game import color_name, review_text, variation_text

        game = self.chess_match
        index = self.chess_review_index
        board = game.board
        played = board.peek() if board.move_stack else None
        group = "chess-board"
        self.canvas.delete(group)
        review = None
        line_text = ""
        if index is not None:
            position = game.position_before(index)
            board = position.copy()
            played = game.board.move_stack[index]
            review = self.chess_reviews.get(index)
            suggested = chess.Move.from_uci(review.best_move) if review else None
            move_number = f"{position.fullmove_number}{'.' if position.turn else '…'}"
            title = f"{index+1} / {len(game.board.move_stack)} · Gespielt {move_number} {san(position, played)}"
            text = self.chess_match_error or (review_text(position, played, review) if review else "Stockfish analysiert diese Stellung …")
            if review and review.variation:
                ply = self.chess_variation_ply or 0
                line_text = variation_text(position, review)
                if self.chess_variation_ply is not None:
                    for move in review.variation[:ply]:
                        board.push_uci(move)
                    played = board.peek() if ply else None
                    suggested = chess.Move.from_uci(review.variation[ply]) if ply < len(review.variation) else None
                    title = f"Variante · {ply} / {len(review.variation)}"
            if self.chess_variation_ply is None:
                board.push(played)
                suggested = None
            self.draw_chess_position(board, played=played, suggested=suggested)
        else:
            self.draw_chess_position(board, self.chess_selected, played)
            title = game.result or f"{color_name(board.turn)} am Zug"
            if game.result:
                text = game.result
            else:
                text = ("Du bist am Zug." if board.turn == game.player else "Stockfish denkt …")
                if board.is_check():
                    text = f"{color_name(board.turn)} steht im Schach. " + text
                if self.chess_match_error:
                    text = self.chess_match_error
        bottom = self.chess_match_bottom
        self.canvas.create_text(23, bottom+70, text=title, anchor="nw", fill=INK, width=392,
                                font=("Helvetica", 13, "bold"), tags=(group,))
        if text != title:
            self.canvas.create_text(23, bottom+102, text=text, anchor="nw", justify="left", fill=MUTED, width=392,
                                    font=("Helvetica", 12), tags=(group, "chess-match-detail"))
        visible = set()
        if index is not None:
            visible.update(action for _, action in MATCH_NAV)
        elif game.result:
            if game.board.move_stack:
                visible.add("review")
        else:
            visible.add("resign")
            if board.turn == game.player and board.can_claim_draw():
                visible.add("draw")
        if self.chess_match_error:
            visible.add("retry")
        for action, button in self.chess_match_buttons.items():
            self.canvas.itemconfigure(f"chess-match-{action}", state="normal" if action in visible else "hidden")
            enabled = action in visible and (index is None or action == "retry" or (
                index > 0 if action in {"first", "previous"} else index < len(game.board.move_stack)-1))
            button.configure(state="normal" if enabled else "disabled")
        detail = self.canvas.bbox("chess-match-detail")
        history_top = max(bottom+164, detail[3]+15 if detail else 0)
        self.canvas.itemconfigure("chess-match-history", state="normal" if index is not None else "hidden")
        end = bottom+169
        if index is not None:
            self.canvas.create_text(24, history_top, anchor="nw", text="Partiehistorie", fill=INK,
                                    font=("Helvetica", 11, "bold"), tags=(group,))
            self.canvas.coords("chess-match-history", 222, history_top+43)
            end = history_top+75
        for action, button in self.chess_line_buttons.items():
            tag = f"chess-match-{action}"
            self.canvas.itemconfigure(tag, state="normal" if line_text else "hidden")
            valid = ((self.chess_variation_ply or 0) > 0 if action == "line-back" else
                     self.chess_variation_ply is not None if action == "played" else
                     bool(line_text) and (self.chess_variation_ply or 0) < len(review.variation))
            button.configure(state="normal" if valid else "disabled")
            self.canvas.coords(tag, {"line-back": 88, "played": 222, "line-next": 355}[action], history_top+93)
        if line_text:
            self.canvas.create_text(24, history_top+118, anchor="nw", text=line_text, fill=MUTED, width=394,
                                    font=("Helvetica", 11), tags=(group, "chess-match-line"))
            box = self.canvas.bbox("chess-match-line")
            end = max(history_top+162, box[3]+16 if box else 0)
        self.canvas.configure(scrollregion=(0, 0, 440, max(end, detail[3]+18 if detail else 0)))
        self.status.configure(text=text, foreground=INK)
        if index is None and game.result:
            outcome = game.board.outcome()
            if outcome is not None and outcome.winner == game.player:
                self.show_success(status=text, explanation=text)
