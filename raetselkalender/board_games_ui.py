"""Responsive playing surfaces for Quoridor, Amazons, Reversi and Hex."""
from math import cos, hypot, pi, sin, sqrt
from secrets import randbits

from .puzzle import Puzzle
from .solver import Model
from .strategy_games import (BLOCK, EMPTY, RULES, TITLES, StrategyGame, engine_move,
                             pawn_moves, queen_targets, reversi_moves, set_cell)

INK, MUTED = "#233a32", "#617269"
BLUE, RED = "#286393", "#b24451"
TOP = 78


class BoardGamesUI:
    def start_board_game(self, variant, seed):
        self.load_puzzle(Puzzle(variant, TITLES[variant], RULES[variant], Model({}, []), {}, {},
                                {"kind": "strategy-game"}, seed if seed is not None else randbits(48),
                                self.level.get()))

    def render_board_game(self):
        self.activity_controls = []
        self.game = StrategyGame(self.puzzle.type_id, self.puzzle.seed, self.puzzle.difficulty)
        self.game_wall = None
        self.game_selected = None
        self.game_destination = None
        self.game_focus = None
        self.game_controls = []
        if self.game.variant == "quoridor":
            for i, (label, mode) in enumerate((("Figur ziehen", None), ("Mauer ↔", 0), ("Mauer ↕", 1))):
                self.game_controls.append(self.activity_button(
                    label, lambda value=mode: self.set_game_wall(value), 86+144*i, 54, 132, height=34))
        elif self.game.variant == "amazons":
            self.game_cancel_button = self.activity_button("Auswahl zurück", self.clear_amazon_selection,
                                                           337, 42, 130, height=32, style="TButton")
        self.canvas.configure(cursor="hand2")
        self.canvas.bind("<Button-1>", self.click_board_game)
        for key, dr, dc in (("<Up>",-1,0), ("<Down>",1,0), ("<Left>",0,-1), ("<Right>",0,1)):
            self.canvas.bind(key, lambda event, r=dr, c=dc: self.focus_game_cell(r,c))
        self.canvas.bind("<Return>", self.enter_game_cell)
        self.canvas.bind("<KeyPress-space>", self.enter_game_cell)
        self.paint_board_game()

    def cancel_board_game(self):
        if getattr(self, "board_game_job", None) is not None:
            self.root.after_cancel(self.board_game_job)
            self.board_game_job = None

    def set_game_wall(self, mode):
        if self.game.turn == 0 and self.game.result is None and not self.busy:
            self.game_wall = mode
            self.canvas.focus_set()
            self.paint_board_game()

    def clear_amazon_selection(self):
        self.game_selected = self.game_destination = None
        self.paint_board_game()

    def game_position(self, index):
        row, col = divmod(index, self.game.size)
        if self.game.variant == "hex":
            return (36 + sqrt(3)*15*(col+row/2), 66+22.5*row)
        step = {"quoridor":43, "amazons":60, "reversi":53}[self.game.variant]
        return 24+(col+.5)*step, TOP+(row+.5)*step

    def game_step(self):
        return self.game_position(1)[0]-self.game_position(0)[0]

    def click_board_game(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        if self.game.variant == "quoridor" and self.game_wall is not None:
            step = self.game_step()
            row, col = round((y-TOP)/step)-1, round((x-24)/step)-1
            if 0 <= row < 8 and 0 <= col < 8:
                self.play_board_move((self.game_wall, row, col))
            return
        index = min(range(self.game.size**2), key=lambda i: hypot(x-self.game_position(i)[0], y-self.game_position(i)[1]))
        cx, cy = self.game_position(index)
        if (hypot(x-cx, y-cy) <= 15 if self.game.variant == "hex"
                else max(abs(x-cx), abs(y-cy)) <= self.game_step()/2):
            self.select_game_cell(index)

    def focus_game_cell(self, dr, dc):
        size = self.game.size
        if self.game_focus is None:
            self.game_focus = size*(size//2)+size//2
        else:
            r, c = divmod(self.game_focus, size)
            self.game_focus = min(size-1,max(0,r+dr))*size+min(size-1,max(0,c+dc))
        self.paint_board_game()
        x, y = self.game_position(self.game_focus)
        self.scroll_game_cell(x, y)
        return "break"

    def scroll_game_cell(self, x, y):
        left, top = self.canvas.canvasx(0), self.canvas.canvasy(0)
        width, height = self.canvas.winfo_width()/self.canvas.zoom, self.canvas.winfo_height()/self.canvas.zoom
        _, _, right, bottom = self.canvas.logical_region
        if not left+16 < x < left+width-16:
            self.canvas.xview_moveto(max(0, (x-width/2)/right))
        if not top+16 < y < top+height-16:
            self.canvas.yview_moveto(max(0, (y-height/2)/bottom))

    def enter_game_cell(self, event):
        if self.game_focus is not None:
            if self.game.variant == "quoridor" and self.game_wall is not None:
                row, col = divmod(self.game_focus, self.game.size)
                self.play_board_move((self.game_wall,row,col))
            else:
                self.select_game_cell(self.game_focus)
        return "break"

    def select_game_cell(self, index):
        game = self.game
        if self.busy or game.turn != 0 or game.result is not None:
            return
        if game.variant != "amazons":
            self.play_board_move(index)
            return
        board = game.board
        if self.game_destination is not None:
            self.play_board_move((self.game_selected, self.game_destination, index))
        elif board[index] == 0:
            self.game_selected = index
            self.paint_board_game()
        elif self.game_selected is not None and index in queen_targets(board, self.game_selected):
            self.game_destination = index
            self.paint_board_game()

    def play_board_move(self, action):
        game = self.game
        if self.busy or game.turn != 0 or game.result is not None:
            return
        if not game.play(action):
            if isinstance(action, tuple) and game.variant == "quoridor":
                self.status.configure(text="Die Mauer passt hier nicht. Beide Seiten brauchen einen offenen Weg.",
                                      foreground="#9a3c30")
            return
        self.game_wall = self.game_selected = self.game_destination = None
        self.paint_board_game()
        if game.turn == 1 and game.result is None:
            self.board_game_job = self.root.after(180, lambda: self.advance_board_game(game))

    def advance_board_game(self, game):
        self.board_game_job = None
        if self.puzzle.view["kind"] != "strategy-game" or game is not self.game:
            return
        if self.busy:
            self.board_game_job = self.root.after(180, lambda: self.advance_board_game(game))
            return
        game.play(engine_move(game))
        self.paint_board_game()
        if game.turn == 1 and game.result is None:
            self.board_game_job = self.root.after(180, lambda: self.advance_board_game(game))

    def paint_board_game(self):
        c, game = self.canvas, self.game
        c.delete("strategy-board")
        tag = ("strategy-board",)
        size, variant = game.size, game.variant
        ready = game.turn == 0 and game.result is None
        step = self.game_step()
        positions = range(size**2)
        color = (BLUE, RED)
        board = game.board
        targets = set()
        if variant == "quoridor":
            targets = set(pawn_moves(board,0)) if ready and self.game_wall is None else set()
            for i, button in enumerate(self.game_controls):
                button.configure(state="normal" if ready and (i == 0 or board.reserves[0]) else "disabled",
                                 style="DifficultyOn.TButton" if (None,0,1)[i] == self.game_wall else "TButton")
            tiles = [EMPTY] * (size**2)
            for side, position in enumerate(board.pawns):
                tiles[position] = side
            status = f"Mauern · Du {board.reserves[0]} · Engine {board.reserves[1]}"
        elif variant == "amazons":
            self.game_cancel_button.configure(state="normal" if self.game_selected is not None else "disabled")
            tiles = board
            if self.game_destination is not None:
                tiles = set_cell(set_cell(board,self.game_selected,EMPTY),self.game_destination,0)
                targets = set(queen_targets(tiles, self.game_destination))
                status = "Pfeil schießen · wähle ein markiertes Feld"
            elif self.game_selected is not None:
                targets = set(queen_targets(board, self.game_selected))
                status = "Amazone ziehen · wähle ein markiertes Feld"
            else:
                status = "Du · Blau   /   Engine · Rot"
        else:
            tiles = board
            if variant == "reversi":
                targets = {pos for pos, _ in reversi_moves(board,0)} if ready else set()
                status = f"Schwarz · Du {board.count(0)}        Weiß · Engine {board.count(1)}"
                color = ("#1a2525", "#fff9dd")
            else:
                status = "Du · Blau von oben nach unten   /   Engine · Rot von links nach rechts"
        c.create_text(24, 17, anchor="nw", text=status, fill=INK, width=410,
                      font=("Helvetica", 11, "bold"), tags=tag)
        last = game.last if isinstance(game.last,int) else game.last[-1] if variant == "amazons" and game.last else None
        if variant == "hex":
            self.paint_hex_tiles(tiles, last)
        else:
            if variant == "reversi":
                edge = 24+size*step
                bottom = TOP+size*step
                c.create_rectangle(12,TOP-12,edge+13,bottom+16,fill="#152928",outline="#101a1a",width=2,tags=tag)
                c.create_line(16,bottom+10,edge+8,bottom+10,edge+8,TOP-5,fill="#324344",width=4,tags=tag)
            for i in positions:
                r, col = divmod(i, size)
                x, y = self.game_position(i)
                base = {"reversi":("#237b61","#237b61"), "quoridor":("#e8dbc2","#ddd0b9"),
                        "amazons":("#e5cba2","#b79472")}[variant][(r+col)%2]
                half = step/2
                border = "#81d8f5" if self.game_focus == i else "#eaba5f" if last == i else "#173b36" if variant=="reversi" else "#635f49"
                c.create_rectangle(x-half,y-half,x+half,y+half,fill=base,outline=border,
                                   width=3 if self.game_focus == i or last == i else 1, tags=(*tag,f"strategy-cell:{i}"))
                occupant = tiles[i]
                if occupant in (0,1):
                    selected = i == self.game_selected and self.game_destination is None
                    if variant == "reversi":
                        c.create_oval(x-half+6,y-half+9,x+half-6,y+half-3,fill="#154c41",outline="",tags=tag)
                    c.create_oval(x-half+6,y-half+6,x+half-6,y+half-6,
                                  fill=color[occupant],outline="#ffe2a8" if selected else "#244b45",
                                  width=3 if selected else 2,tags=tag)
                    if variant == "reversi":
                        c.create_oval(x-13,y-13,x+13,y+13,outline=("#647572","#d8d5be")[occupant],width=1.5,tags=tag)
                    else:
                        mark = "♛" if variant == "amazons" else ("●","×")[occupant]
                        c.create_text(x,y,text=mark,fill="white",font=("Helvetica",17,"bold"),tags=tag)
                elif occupant == BLOCK:
                    c.create_rectangle(x-10,y-10,x+10,y+10,fill="#7d453c",outline="#3e3024",tags=tag)
                    c.create_text(x,y,text="×",fill="#ffe2a8",font=("Helvetica",17,"bold"),tags=tag)
                elif i in targets:
                    c.create_oval(x-5,y-5,x+5,y+5,fill="#aadbba" if variant=="reversi" else "#f1db7b",
                                  outline="#173b36",tags=tag)
            if variant == "reversi":
                for r in (2, 6):
                    for col in (2, 6):
                        x,y = 24+col*step, TOP+r*step
                        c.create_oval(x-3,y-3,x+3,y+3,fill="#173732",outline="",tags=tag)
            if variant == "quoridor":
                c.create_line(24,TOP,24+step*size,TOP,fill=BLUE,width=4,tags=tag)
                c.create_line(24,TOP+step*size,24+step*size,TOP+step*size,fill=RED,width=4,tags=tag)
                for axis,r,col in board.walls:
                    x, y = 24+(col+1)*step, TOP+(r+1)*step
                    dx, dy = (step-2,0) if axis == 0 else (0,step-2)
                    c.create_line(x-dx,y-dy,x+dx,y+dy,fill="#61442e",width=7,capstyle="round",tags=tag)
                if ready and self.game_wall is not None:
                    for r in range(8):
                        for col in range(8):
                            x, y = 24+(col+1)*step, TOP+(r+1)*step
                            c.create_oval(x-3,y-3,x+3,y+3,fill=BLUE,outline="",tags=tag)
            c.configure(scrollregion=(0, 0, max(466,48+size*step), TOP+size*step+17))
        result = {0:"Du gewinnst!", 1:"Die Engine gewinnt.", "draw":"Remis."}.get(game.result)
        if result is None:
            result = "Du bist am Zug." if ready else "Die Engine denkt …"
            if game.passes:
                result = ("Die Engine passt. " if ready else "Du musst passen. ") + result
        self.status.configure(text=result, foreground=INK)
        if game.result == 0:
            self.show_success(status=result, explanation=status if variant == "reversi" else "")

    def paint_hex_tiles(self, tiles, last):
        c = self.canvas
        regular = ("strategy-board",)
        n = self.game.size
        for i, player in enumerate(tiles):
            x,y = self.game_position(i)
            verts = [(x+15*cos(-pi/2+j*pi/3), y+15*sin(-pi/2+j*pi/3)) for j in range(6)]
            c.create_polygon(*(v for point in verts for v in point), fill="#f6f0df",
                             outline=BLUE if self.game_focus==i else "#948d7d",
                             width=3 if self.game_focus==i else 1, tags=(*regular,f"strategy-cell:{i}"))
            if player != EMPTY:
                c.create_oval(x-9,y-9,x+9,y+9,fill=(BLUE,RED)[player],
                              outline="#efc765" if last==i else "#383f3e",width=2,tags=regular)
            r,col = divmod(i,n)
            for condition, edges, color in ((r==0, (5,0), BLUE), (r==n-1,(2,3),BLUE),
                                           (col==0,(4,3),RED),(col==n-1,(1,0),RED)):
                if condition:
                    for edge in edges:
                        c.create_line(*verts[edge],*verts[(edge+1)%6],fill=color,width=3,tags=regular)
        c.configure(scrollregion=(0, 0, 458, 316))
