"""Printed calendar clues and X/O cells without obscuring answer inputs."""

INK, ACCENT, PAPER = '#233a32', '#27644c', '#fffef9'


class CalendarUI:
    def render_nest(self):
        left, top, step = self.nest_geometry = 28, 28, 70
        view = self.puzzle.view
        owner = {key: i for i, group in enumerate(view['regions']) for key in group}
        for r in range(6):
            for c in range(6):
                key, x, y = f'{r},{c}', left+c*step, top+r*step
                shade = ('#fffef9', '#f0f3e9')[owner[key] % 2]
                self.canvas.create_rectangle(x, y, x+step, y+step, fill=shade, outline='#b9c6b7',
                                             tags=('nest-cell', f'nest-cell:{key}'))
                if key in view['labels']:
                    self.canvas.create_text(x+step/2, y+step/2, text=str(view['labels'][key]),
                        fill=INK, font=('Helvetica', 23, 'bold'), tags=('nest-clue',))
                else:
                    self.register_click_value(key)
                for dr, dc, segment in ((-1, 0, (x, y, x+step, y)), (0, -1, (x, y, x, y+step))):
                    if owner.get(f'{r+dr},{c+dc}') != owner[key]:
                        self.canvas.create_line(*segment, fill=INK, width=3, tags=('nest-boundary',))
        self.canvas.create_line(left+6*step, top, left+6*step, top+6*step, left, top+6*step,
                                fill=INK, width=3, tags=('nest-boundary',))
        self.canvas.configure(cursor='hand2', scrollregion=(0, 0, 476, 476))
        self.canvas.bind('<Button-1>', self.click_nest)

    def click_nest(self, event):
        left, top, step = self.nest_geometry
        r = int((self.canvas.canvasy(event.y)-top)//step)
        c = int((self.canvas.canvasx(event.x)-left)//step)
        self.toggle_click_cell(f'{r},{c}')

    def paint_nest(self):
        self.canvas.delete('nest-mark')
        left, top, step = self.nest_geometry
        for key, var in self.vars.items():
            r, c = map(int, key.split(','))
            x, y = left+(c+.5)*step, top+(r+.5)*step
            if var.get() == '1':
                # Vector artwork remains sharp at every board scale and needs
                # no platform-specific emoji font.
                tags = ('nest-mark', 'nest-egg', f'nest-egg:{key}')
                self.canvas.create_oval(x-17, y-23, x+17, y+23, fill='#f3d58a',
                                        outline='#8b642b', width=2, tags=tags)
                self.canvas.create_line(x-15, y+4, x-7, y-2, x, y+4, x+7, y-2, x+15, y+4,
                                        fill='#bc7845', width=2, tags=tags)
            elif self.note_vars[key].get() and not self.showing_solution:
                tags = ('nest-mark', 'nest-cross', f'nest-cross:{key}')
                self.canvas.create_line(x-16, y-16, x+16, y+16, fill='#7c8980', width=2, tags=tags)
                self.canvas.create_line(x+16, y-16, x-16, y+16, fill='#7c8980', width=2, tags=tags)

    def draw_calendar_marks(self, left, top, step, rows, cols):
        v, canvas = self.puzzle.view, self.canvas
        for cage in v.get('cage_sums',[]):
            present=set(cage['cells'])
            for key in cage['cells']:
                r,c=map(int,key.split(','));x,y=left+c*step,top+r*step
                for neighbor,segment in ((f'{r-1},{c}',(x+3,y+3,x+step-3,y+3)),
                    (f'{r+1},{c}',(x+3,y+step-3,x+step-3,y+step-3)),
                    (f'{r},{c-1}',(x+3,y+3,x+3,y+step-3)),
                    (f'{r},{c+1}',(x+step-3,y+3,x+step-3,y+step-3))):
                    if neighbor not in present:
                        canvas.create_line(*segment,fill=ACCENT,width=1.3,dash=(3,3),tags=('killer-cage',))
        for r, c, total in v.get('intersection_sums', []):
            x, y = left+(c+1)*step, top+(r+1)*step
            tags = ('mini-sum', f'mini-sum:{r},{c}')
            canvas.create_rectangle(x-20, y-17, x+20, y+17, fill='#dceaf0', outline=ACCENT, width=1.5, tags=tags)
            canvas.create_text(x, y, text=str(total), fill=INK, font=('Helvetica', 14, 'bold'), tags=tags)
        if 'diagonal_sums' in v:
            right, bottom = left+cols*step, top+rows*step
            for direction, total, sign, y in (('main', v['diagonal_sums'][0], 1, bottom),
                                            ('anti', v['diagonal_sums'][1], -1, top)):
                canvas.create_line(right-6, y-sign*6, right+25, y+sign*25, arrow='last', width=2,
                                   fill=INK, tags=('diagonal-arrow', f'diagonal-arrow:{direction}'))
                canvas.create_text(right+43, y+sign*43, text=str(total), fill=INK,
                                   font=('Helvetica', 17, 'bold'), tags=('diagonal-sum', f'diagonal-sum:{direction}'))
        if v.get('sum_cells'):
            for axis, hints in ((0, v['row_hints']), (1, v['col_hints'])):
                for i, hint in enumerate(hints):
                    x, y = (left+cols*step, top+i*step) if axis == 0 else (left+i*step, top+rows*step)
                    tags = ('sum-cell', f'sum-cell:{axis}:{i}')
                    canvas.create_rectangle(x, y, x+step, y+step, fill='#dceaf0', outline='#9aafb3', tags=tags)
                    canvas.create_text(x+step/2, y+step/2, text=str(hint[0]), font=('Helvetica', 17, 'bold'), fill=INK, tags=tags)
            canvas.create_line(left+cols*step, top, left+cols*step, top+rows*step, width=4, fill=INK)
            canvas.create_line(left, top+rows*step, left+cols*step, top+rows*step, width=4, fill=INK)
        for a, b in v.get('door_edges', []):
            r, c = map(int, a.split(','))
            rr, cc = map(int, b.split(','))
            x, y = left+(c+cc+1)*step/2, top+(r+rr+1)*step/2
            segment = (x, y-step/2+3, x, y+step/2-3) if r == rr else (x-step/2+3, y, x+step/2-3, y)
            tags = ('door-edge', f'door-edge:{a}:{b}')
            canvas.create_line(*segment, fill=PAPER, width=5, tags=tags)
            canvas.create_line(*segment, fill='#398db5', width=3, dash=(4, 3), tags=tags)

    def is_two_state_board(self):
        """Every cell takes one of two values. Clicks go from empty through both and back."""
        return self.puzzle.type_id in ("binaersystem", "kaesekaestchen")

    def two_state_symbols(self):
        """The values in click order, each with its symbol."""
        return {"0": "0", "1": "1"} if self.puzzle.type_id == "binaersystem" else {"1": "X", "0": "O"}

    def render_two_state(self):
        binary = self.puzzle.type_id == "binaersystem"
        self.two_state_geometry = (8, 8, 44) if binary else (28, 28, 48)
        self.two_state_cursor = None
        left, top, step = self.two_state_geometry
        symbols = self.two_state_symbols()
        for key in self.puzzle.model.domains:
            r, c = map(int, key.split(','))
            x, y = left+c*step, top+r*step
            given = key in self.puzzle.givens
            self.canvas.create_rectangle(x, y, x+step, y+step, fill='#edf0e7' if binary and given else PAPER,
                                         outline='#aebdb1', tags=('two-state-cell', f'two-state-cell:{key}'))
            if given:
                self.canvas.create_text(x+step/2, y+step/2, text=symbols[str(self.puzzle.givens[key])],
                                        fill=INK, font=('Helvetica', 22, 'bold'), tags=('two-state-given',))
            else:
                self.register_click_value(key)
        cells = [tuple(map(int, key.split(','))) for key in self.puzzle.model.domains]
        right, bottom = (start+(max(cell[axis] for cell in cells)+1)*step+start for axis, start in ((1, left), (0, top)))
        self.canvas.bind('<Button-1>', self.click_two_state)
        for sequence, direction in (("<Left>", (0, -1)), ("<Right>", (0, 1)), ("<Up>", (-1, 0)), ("<Down>", (1, 0))):
            self.canvas.bind(sequence, lambda event, step=direction: self.move_two_state(*step))
        for sequence in ("<KeyPress-space>", "<Return>"):
            self.canvas.bind(sequence, lambda event: self.type_two_state())
        for value, symbol in symbols.items():
            for char in {symbol, symbol.lower()}:
                self.canvas.bind(f"<KeyPress-{char}>", lambda event, value=value: self.type_two_state(value))
        self.canvas.bind("<BackSpace>", lambda event: self.type_two_state(""))
        self.canvas.bind("<Delete>", lambda event: self.type_two_state(""))
        self.canvas.configure(cursor='hand2', scrollregion=(0, 0, right, bottom))

    def click_two_state(self, event):
        if self.busy or self.showing_solution:
            return
        left, top, step = self.two_state_geometry
        r = int((self.canvas.canvasy(event.y)-top)//step)
        c = int((self.canvas.canvasx(event.x)-left)//step)
        self.two_state_cursor = None
        self.canvas.delete("two-state-cursor")
        self.change_two_state(f'{r},{c}')

    def change_two_state(self, key, value=None):
        """Continue the click order, or set one value from the keyboard."""
        if key not in self.vars:
            return
        symbols = self.two_state_symbols()
        if self.note_mode:
            if self.vars[key].get():
                return
            first, second = symbols.values()
            marks = ('', first, second, f'{first},{second}')
            noted = [symbol for symbol in (first, second) if symbol in self.note_vars[key].get()]
            if value is None:
                mark = marks[(marks.index(",".join(noted))+1) % 4]
            elif value:
                mark = ",".join(symbol for symbol in (first, second) if (symbol in noted) != (symbol == symbols[value]))
            else:
                mark = ""
            self.note_vars[key].set(mark)
            return
        if value is None:
            order = ('', *symbols)
            value = order[(order.index(self.vars[key].get())+1) % 3]
        self.updating = True
        self.note_vars[key].set('')
        self.vars[key].set(value)
        self.updating = False
        # The next click may still turn this symbol into the intended one.
        self.cycled_key = key
        self.on_change()

    def move_two_state(self, dr, dc):
        if self.busy or self.showing_solution:
            return "break"
        if self.two_state_cursor is None:
            self.two_state_cursor = next(iter(self.vars))
        else:
            r, c = map(int, self.two_state_cursor.split(","))
            target = f"{r+dr},{c+dc}"
            if target in self.puzzle.model.domains:
                self.two_state_cursor = target
        self.draw_two_state_cursor()
        return "break"

    def type_two_state(self, value=None):
        if not self.busy and not self.showing_solution:
            if self.two_state_cursor is None:
                return self.move_two_state(0, 0)
            self.change_two_state(self.two_state_cursor, value)
        return "break"

    def draw_two_state_cursor(self):
        self.canvas.delete("two-state-cursor")
        if self.two_state_cursor is None or self.showing_solution:
            return
        left, top, step = self.two_state_geometry
        r, c = map(int, self.two_state_cursor.split(","))
        x, y = left+c*step, top+r*step
        self.canvas.create_rectangle(x+2, y+2, x+step-2, y+step-2, fill="", outline="#17619b", width=3,
                                     tags=("two-state-cursor",))

    def paint_two_state(self):
        self.canvas.delete('two-state-mark')
        left, top, step = self.two_state_geometry
        symbols = self.two_state_symbols()
        for key, var in self.vars.items():
            r, c = map(int, key.split(','))
            if var.get() in symbols:
                self.canvas.create_text(left+(c+.5)*step, top+(r+.5)*step,
                    text=symbols[var.get()], fill=ACCENT, font=('Helvetica', 22, 'bold'),
                    tags=('two-state-mark', f'two-state-mark:{key}'))
            elif self.note_vars[key].get() and not self.showing_solution:
                self.canvas.create_text(left+c*step+4, top+r*step+4, text=self.note_vars[key].get(),
                    fill='#63736a', anchor='nw', font=('Helvetica', 9), tags=('two-state-mark',))
        self.draw_two_state_cursor()