"""Number boards with typed entries: grids, diagrams, string of pearls and sums in arrows."""
from .diagonal_ui import WINDOW_COLOR
from .diagram_geometry import circle_link

PAPER = "#fffef9"
INK = "#233a32"
ACCENT = "#27644c"
MUTED = "#63736a"
LINE = "#d1d8cf"


class GridUI:
    def render_diagram(self):
        p, v = self.puzzle, self.puzzle.view
        positions = v["positions"]
        for a, b in v.get("links", []):
            self.canvas.create_line(*circle_link(positions[a], positions[b]), fill=MUTED, width=2,
                                    tags=("diagram-link", f"link:{a}:{b}"))
        for key, polygon in v.get("polygons", {}).items():
            self.canvas.create_polygon(*polygon, fill="#edf0e7" if key in p.givens else PAPER,
                                       outline=INK, width=1, tags=("hive-triangle",))
        if v.get("polygons"):
            for i, group in enumerate(v.get("groups", [])):
                boundary = [point for key in group for point in v["polygons"][key][2:4]]
                self.canvas.create_polygon(*boundary, fill="", outline=INK, width=4,
                                           tags=("hive-outline", f"hive:{i}"))
        for key, (x, y) in positions.items():
            if not v.get("polygons"):
                if v.get("tiles"):
                    self.canvas.create_rectangle(x-25, y-22, x+25, y+22, outline=INK, fill=PAPER)
                else:
                    self.canvas.create_oval(x-29, y-29, x+29, y+29, outline=INK, fill=PAPER, width=2)
            if v.get("labels") and (key != "Mitte" or v.get("center_label", True)):
                label_x, label_y = v.get("label_positions", {}).get(key, (x, y-42))
                self.canvas.create_text(label_x, label_y, text=key, fill=MUTED, font=("Helvetica", 11, "bold"))
            if key in p.givens:
                self.canvas.create_text(x, y, text=str(p.givens[key]), fill=INK, font=("Helvetica", 14, "bold"))
            else:
                self.add_entry(key, x, y, v.get("entry_size", 35))
        y = v["height"]
        equations = v.get("equations", [])
        columns = v.get("equation_columns", 1)
        count_rows = (len(equations)+columns-1)//columns
        column_width = (v["width"]-56)/columns
        for i, equation in enumerate(equations):
            column, row = divmod(i, count_rows)
            self.canvas.create_text(28+column*column_width, y+row*32,
                text=equation.replace("−", "-"), anchor="nw", width=column_width-12,
                fill=INK, font=("Helvetica", 13), tags=("diagram-equation", f"equation:{i}"))
        y += count_rows*32
        self.canvas.configure(scrollregion=(0, 0, v["width"], y+25))

    def render_pearls(self):
        p, view = self.puzzle, self.puzzle.view
        step, margin, radius = 54, 30, 21
        xy = lambda key: (margin+int(key.split(',')[1])*step,
                          margin+int(key.split(',')[0])*step)
        for i, path in enumerate(view["paths"]):
            for a, b in zip(path, path[1:]):
                self.canvas.create_line(*circle_link(xy(a), xy(b), radius), fill=INK, width=3,
                    tags=("pearl-link", f"string:{i}", f"pearl-link:{a}:{b}"))
        for key in p.model.domains:
            x, y = xy(key)
            r, c = map(int, key.split(","))
            main, other = r == c, r+c == view["size"]-1
            bg = "#e9e2f5" if main and other else "#e4edf9" if main else "#fff0cb" if other else PAPER
            self.cell_bgs[key] = bg
            tag = f"pearl:{key}"
            diagonal_tags = (("pearl-diagonal-main",) if main else ()) + (("pearl-diagonal-other",) if other else ())
            self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius, fill=bg,
                outline=INK, width=1.5, tags=("pearl", tag)+diagonal_tags)
            if key in p.givens:
                self.canvas.create_text(x, y, text=str(p.givens[key]), fill=INK,
                    font=("Helvetica", 15, "bold"))
            else:
                self.add_entry(key, x, y, 28, borderless=True)
                self.entries[key].configure(bg=bg)
                self.entries[key].bind("<FocusIn>", lambda event, t=tag:
                    self.canvas.itemconfigure(t, outline=ACCENT, width=3))
                self.entries[key].bind("<FocusOut>", lambda event, t=tag:
                    self.canvas.itemconfigure(t, outline=INK, width=1.5),add="+")
                self.canvas.tag_bind(tag, "<Button-1>", lambda event, k=key: self.entries[k].focus_set())
        extent = 2*margin+(view["size"]-1)*step
        self.canvas.create_text(12, extent+2, text="Blau und Gelb markieren die Diagonalen; die Mitte gehört zu beiden.",
                                anchor="nw", fill=MUTED, font=("Helvetica", 9), width=extent-24)
        self.canvas.configure(scrollregion=(0, 0, extent, extent+34))

    def render_kakuro(self):
        p, v = self.puzzle, self.puzzle.view
        step, margin = 46, 20
        rows, cols = v["rows"], v["cols"]
        for r in range(-1, rows):
            for c in range(-1, cols):
                key = f"{r},{c}"
                x, y = margin+(c+1)*step, margin+(r+1)*step
                outside = r == -1 or c == -1
                tags = ("kakuro-external-clue",) if outside else ("kakuro-cell",)
                if key in p.model.domains:
                    bg = "#edf0e7" if key in p.givens else PAPER
                    self.canvas.create_rectangle(x, y, x+step, y+step, fill=bg, outline=LINE, tags=tags)
                    if key in p.givens:
                        self.canvas.create_text(x+step/2, y+step/2, text=str(p.givens[key]),
                                               fill=INK, font=("Helvetica", 15, "bold"))
                    else:
                        self.add_entry(key, x+step/2, y+step/2, step-10)
                else:
                    hint = v["hints"].get(key, {})
                    if not outside or hint:
                        self.canvas.create_rectangle(x, y, x+step, y+step, fill="#31576d", outline=LINE, tags=tags)
                    color = PAPER
                    if hint:
                        self.canvas.create_line(x, y, x+step, y+step, fill="#aebdb1")
                    if "right" in hint:
                        self.canvas.create_line(x+5, y+12, x+19, y+12, arrow="last", arrowshape=(4, 5, 2), fill=color)
                        self.canvas.create_text(x+step-4, y+12, text=str(hint['right']), anchor="e",
                            fill=color, font=("Helvetica", 11, "bold"), tags=("kakuro-sum",f"kakuro-sum:{key}:right"))
                    if "down" in hint:
                        self.canvas.create_line(x+9, y+step-23, x+9, y+step-5, arrow="last", arrowshape=(4, 5, 2), fill=color)
                        self.canvas.create_text(x+18, y+step-12, text=str(hint['down']), anchor="w",
                            fill=color, font=("Helvetica", 11, "bold"), tags=("kakuro-sum",f"kakuro-sum:{key}:down"))
        if v.get("blocks"):
            left,top = margin+step,margin+step
            for i in (0,3,6,9):
                self.canvas.create_line(left+i*step,top,left+i*step,top+rows*step,
                                        fill=INK,width=2.5,tags=("kakuro-block",))
                self.canvas.create_line(left,top+i*step,left+cols*step,top+i*step,
                                        fill=INK,width=2.5,tags=("kakuro-block",))
        if any(v["missing"].values()):
            self.canvas.create_text(margin+(cols+1)*step+12, margin+step/2, text="Fehlt in der Zeile",
                anchor="w", fill=MUTED, font=("Helvetica", 10, "bold"))
        for row, digits in v["missing"].items():
            if not digits:
                continue
            self.canvas.create_text(margin+(cols+1)*step+12, margin+(int(row)+1.5)*step,
                text=", ".join(map(str, digits)), anchor="w", fill=INK,
                font=("Helvetica", 11), tags=("kakuro-missing", f"kakuro-missing:{row}"))
        self.canvas.configure(scrollregion=(0, 0, margin+(cols+1)*step+170, margin+(rows+1)*step+28))

    def render_grid(self):
        p, v = self.puzzle, self.puzzle.view
        rows, cols = v.get("rows", v["size"]), v.get("cols", v["size"])
        step = v.get('cell_size', 51 if max(rows, cols) <= 9 else 44)
        bottom_right = v.get("hints_side") == "bottom-right"
        left = 90 if "row_hints" in v and not bottom_right else 28
        top = 68 if 'diagonal_sums' in v else 105 if "col_hints" in v and not bottom_right else 28
        picture = v["kind"] == "picture-nonogram"
        nonogram = self.is_nonogram()
        if nonogram:
            left = 18 + 17 * max(1, max(map(len, v["row_hints"])))
            top = 14 + 15 * max(1, max(map(len, v["col_hints"])))
        xy = lambda key: (left+(int(key.split(',')[1])+.5)*step,
                          top+(int(key.split(',')[0])+.5)*step)
        trees = set(v.get("trees", []))
        for r in range(rows):
            for c in range(cols):
                key = f"{r},{c}"
                x, y = xy(key)
                bg = "#edf0e7" if key in p.givens else PAPER if key in p.model.domains else "#e6ebdf"
                if key in v.get('black_cells', {}):
                    bg = INK
                elif v.get('highlight_diagonals') and (r == c or r+c == rows-1):
                    bg = '#f7f3e7'
                if any(key in group for group in v.get('windows',[])):bg=WINDOW_COLOR
                if key in v.get("shaded", []):
                    bg = "#dce2dc"
                self.cell_bgs[key] = bg
                self.canvas.create_rectangle(x-step/2, y-step/2, x+step/2, y+step/2, fill=bg,
                    outline=LINE, tags=("grid-cell", f"cell:{key}"))
        if picture:
            for r in range(5, rows, 5):
                y = top + r * step
                self.canvas.create_line(left, y, left + cols * step, y, fill="#839b8e", width=2)
            for c in range(5, cols, 5):
                x = left + c * step
                self.canvas.create_line(x, top, x, top + rows * step, fill="#839b8e", width=2)
        if v.get('diagonals'):
            for a,b,c,d in ((0,0,cols,rows),(0,rows,cols,0)):
                segment=(left+a*step,top+b*step,left+c*step,top+d*step)
                self.diagonal_segments.append(segment)
                self.canvas.create_line(*segment,fill=self.sudoku_diagonal_color,width=4,tags=('sudoku-diagonal',))
        regions = {k: i for i, g in enumerate(v.get("regions", [])) for k in g}
        if regions:
            for r in range(rows):
                for c in range(cols):
                    x, y = left+c*step, top+r*step
                    key = f"{r},{c}"
                    if r == 0 or regions.get(key) != regions.get(f"{r-1},{c}"):
                        self.canvas.create_line(x, y, x+step, y, fill=INK, width=3)
                    if c == 0 or regions.get(key) != regions.get(f"{r},{c-1}"):
                        self.canvas.create_line(x, y, x, y+step, fill=INK, width=3)
            self.canvas.create_line(left+cols*step, top, left+cols*step, top+rows*step, fill=INK, width=3)
            self.canvas.create_line(left, top+rows*step, left+cols*step, top+rows*step, fill=INK, width=3)
        if v.get("blocks"):
            for i in range(0, cols+1, 3):
                self.canvas.create_line(left+i*step, top, left+i*step, top+rows*step, fill=INK, width=2)
            for i in range(0, rows+1, 3):
                self.canvas.create_line(left, top+i*step, left+cols*step, top+i*step, fill=INK, width=2)
        for key in p.model.domains:
            x, y = xy(key)
            if p.type_id == "nonogramm" or picture:
                self.register_click_value(key)
            elif key in p.givens:
                self.canvas.create_text(x, y, text=str(p.givens[key]),
                    fill='white' if key in v.get('black_cells', {}) else INK, font=("Helvetica", 15, "bold"))
            else:
                r,c=map(int,key.split(','))
                diagonal_cell=bool(v.get('windows') and (r==c or r+c==rows-1))
                self.add_entry(key, x, y+(6 if v.get("corner_labels") else 0),
                    v.get('entry_size', step-22 if v.get("corner_labels") else step-9),
                    borderless=diagonal_cell,
                    entry_options={'bg':self.cell_bgs[key]} if v.get('windows') else None)
                if diagonal_cell:
                    self.register_diagonal_entry(key)
        for key, label in v.get("corner_labels", {}).items():
            x, y = xy(key)
            self.canvas.create_text(x-step/2+4, y-step/2+3, text=label.replace("−", "-"), anchor="nw",
                                   fill=INK, font=("Helvetica", 9, "bold"))
        for key, label in v.get("labels", {}).items():
            self.canvas.create_text(*xy(key), text=str(label), fill=ACCENT, font=("Helvetica", 17, "bold"))
        for key in trees:
            self.canvas.create_text(*xy(key), text="♠", fill=ACCENT, font=("Helvetica", 24))
        for a, b, kind in v.get("dots", []):
            x1, y1 = xy(a)
            x2, y2 = xy(b)
            x, y = (x1+x2)/2, (y1+y2)/2
            self.canvas.create_oval(x-4, y-4, x+4, y+4, fill=INK if kind == "black" else PAPER, outline=INK)
        for r, hint in enumerate([] if nonogram or v.get('sum_cells') else v.get("row_hints", [])):
            self.canvas.create_text(left+cols*step+16 if bottom_right else left-10, top+(r+.5)*step,
                text=" ".join(map(str, hint)) or "0", anchor="w" if bottom_right else "e",
                fill=INK, font=("Helvetica", 10, "bold"))
        for c, hint in enumerate([] if nonogram or v.get('sum_cells') else v.get("col_hints", [])):
            self.canvas.create_text(left+(c+.5)*step, top+rows*step+16 if bottom_right else top-10,
                text="\n".join(map(str, hint)) or "0", anchor="n" if bottom_right else "s",
                fill=INK, font=("Helvetica", 10, "bold"))
        bottom = top+rows*step+(50 if bottom_right else 28)
        if v.get('sum_cells'):
            bottom = top+(rows+1)*step+28
        if 'diagonal_sums' in v:
            bottom = top+rows*step+80
        if v.get("footer"):
            self.canvas.create_text(left, bottom+4, text=v["footer"], anchor="nw", fill=INK, font=("Helvetica", 12, "bold"))
            bottom += 40
        if p.result is not None:
            self.canvas.create_text(left, bottom+4, text="", anchor="nw", fill=INK,
                font=("Helvetica", 15, "bold"), tags=("puzzle-result",))
            bottom += 35
        self.draw_calendar_marks(left, top, step, rows, cols)
        right = step+28 if v.get('sum_cells') else 90 if 'diagonal_sums' in v else 65 if bottom_right else 28
        self.canvas.configure(scrollregion=(0, 0, left+cols*step+right, bottom))
        if p.type_id == "nonogramm" or picture:
            self.nonogram_geometry = left, top, step, rows, cols
            self.nonogram_paints = {}
            self.canvas.bind('<Button-1>', self.click_nonogram)
            self.canvas.configure(cursor='hand2')
            self.nonogram_toolbar.pack(fill="x", pady=(0, 8), before=self.board_holder)
            self.canvas.bind("<Button-3>", lambda event: self.click_nonogram(event, cross=True))
