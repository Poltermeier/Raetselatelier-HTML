"""Input boards for the logic lab's generated puzzles."""
import tkinter as tk

from .board_canvas import BoardCombobox, BoardEntry
from .einstein_grid import EinsteinRelations
from .logic_lab import CUBE_SYMBOLS, FUNCTIONS, cross, fold_net, machine_candidates, negative
from .solver import Contradiction

INK, MUTED, ACCENT = "#233a32", "#617268", "#27644c"
PAPER, LINE = "#fcfaf3", "#aabbac"
BLUE, GOLD = "#265c86", "#b8782f"
COLORS = ("#33789c", "#af524b", "#388163", "#7956a2", "#ad742d", "#486263")
TIMELINE_TINTS = ("#dcecf4", "#f3e1da", "#dcece2", "#ede3f3", "#f4ead7")
SHAPES = ("Kreis", "Dreieck", "Quadrat", "Raute")
ROLE_TAGS = ("W", "L", "↔")


class LogicLabUI:
    def label_lab_control(self, widget, label):
        pass

    def render_logic_lab(self):
        self.activity_controls = []
        self.lab_inputs = []
        self.lab_choices = []
        self.lab_tests = []
        self.lab_extra_vars = []
        self.lab_board_width = 452
        self.lab_bottom = 200
        mode = self.puzzle.view["mode"]
        if mode == "number":
            self.render_lab_number()
        elif mode == "einsteinraetsel":
            self.render_einstein()
        elif mode == "zeitliniendetektiv":
            self.render_timeline()
        elif mode == "luegnerdorf":
            self.render_liar()
        elif mode == "unbekannte-maschine":
            self.render_machine()
        elif mode == "balkenwaage":
            self.render_balance()
        elif mode == "mustervervollstaendigung":
            self.render_pattern()
        else:
            self.render_cube_net()
        self.lab_check = self.activity_button("Antwort prüfen", self.check_lab, 106, self.lab_bottom+25, 174,
                                              tags=("lab-check",))
        self.canvas.configure(scrollregion=(0, 0, self.lab_board_width, self.lab_bottom+60))

    def lab_text(self, x, y, text, *, size=12, bold=False, color=INK, width=0, tags=()):
        return self.canvas.create_text(x,y,text=text,anchor="nw",font=("Helvetica",size,"bold" if bold else "normal"),
                                       fill=color,width=width,tags=tags)

    def lab_card(self, y, height, x=14, width=424, *, tags=()):
        self.canvas.create_rectangle(x,y,x+width,y+height,fill=PAPER,outline=LINE,width=1.3,tags=tags)

    def lab_variable(self, key):
        if key not in self.vars:
            var = self.vars[key] = tk.StringVar()
            var.trace_add("write", lambda *args: self.on_change())
        return self.vars[key]

    def lab_input(self, x, y, width, label, *, value="", key=None):
        var = self.lab_variable(key) if key else tk.StringVar(value=value)
        control = BoardEntry(self.canvas, justify="center", textvariable=var, font=("Helvetica", 13),
                             bg=PAPER,fg=INK,highlightbackground=LINE)
        if not key:
            self.extra_widgets.append(control)
        self.canvas.create_window(x,y,window=control,width=width,height=36,
                                  tags=(f"assist-field:{key}",) if key else ())
        if key:
            self.entries[key] = control
            control.bind("<Return>", lambda event: self.check_lab() or "break")
        else:
            self.lab_extra_vars.append((var,value))
        self.lab_inputs.append(control)
        self.label_lab_control(control,label)
        return var

    def lab_dropdown(self, x, y, label, options, pick, *, width=120):
        control = BoardCombobox(self.canvas, values=options, state="readonly")
        self.extra_widgets.append(control)
        self.canvas.create_window(x,y,window=control,width=width,height=33)
        control.bind("<<ComboboxSelected>>", lambda event: pick(control.current()-1))
        self.label_lab_control(control,label)
        return control

    def lab_option(self, text, key, value, x, y, *, width=106, label=None):
        button = self.activity_button(text, lambda: self.select_lab_value(key,value),
                                      x,y,width,height=33,style="TButton",
                                      tags=(f"lab-option:{key}:{value}",))
        if label:
            self.label_lab_control(button,label)
        self.lab_choices.append((button,key,value))
        return button

    def render_lab_number(self):
        view = self.puzzle.view
        self.lab_card(18,132)
        self.lab_text(30,33,view["heading"],bold=True,color=BLUE)
        if view.get("fraction_parts"):
            self.draw_lab_equation(view["fraction_parts"])
        elif view.get("number_labels"):
            for index, value in enumerate(view["number_labels"]):
                row,col = divmod(index,3)
                self.canvas.create_text(94+132*col,79+38*row,text=value,fill=INK,
                                        font=("Helvetica",15,"bold"))
        else:
            self.lab_text(30,67,view["prompt"],width=380,size=15)
        self.lab_text(30,177,"Gesuchte Zahl",bold=True)
        self.lab_input(234,185,124,"Gesuchte Zahl",key="Zahl")
        self.lab_bottom = 230

    def draw_lab_equation(self, parts):
        widths = [len(part)*10+8 if isinstance(part,str) else 12+10*max(map(len,part)) for part in parts]
        x = (self.lab_board_width-sum(widths))/2
        font = ("Helvetica",16,"bold")
        for part,width in zip(parts,widths):
            center = x+width/2
            if isinstance(part,str):
                self.canvas.create_text(center,97,text=part,fill=INK,font=font)
            else:
                self.canvas.create_text(center,79,text=part[0],fill=INK,font=font)
                self.canvas.create_line(x+4,97,x+width-4,97,width=1.8,fill=INK)
                self.canvas.create_text(center,115,text=part[1],fill=INK,font=font)
            x += width

    def render_lab_clues(self, y):
        clues = self.puzzle.view["clues"]
        end = y+41+53*len(clues)
        self.lab_card(y,end-y)
        self.lab_text(29,y+13,"Hinweise",bold=True,color=BLUE)
        for i, clue in enumerate(clues,1):
            self.lab_text(29,y+40+(i-1)*53,f"{i}.",color=ACCENT,bold=True)
            self.lab_text(62,y+40+(i-1)*53,clue,width=356,tags=(f"lab-clue:{i-1}",))
        # Keep the check button immediately below the editable board.
        self.lab_scroll_end = end+16

    def render_lab_clue_bar(self):
        self.lab_clue_index = 0
        self.lab_card(10,127)
        self.lab_clue_header = self.lab_text(26,22,"",bold=True,color=BLUE)
        self.lab_clue_text = self.lab_text(26,48,"",width=392)
        self.lab_previous = self.activity_button("‹",lambda:self.navigate_lab_clue(self.lab_clue_index-1),
                                                343,112,42,height=32,style="TButton")
        self.lab_next = self.activity_button("›",lambda:self.navigate_lab_clue(self.lab_clue_index+1),
                                            398,112,42,height=32,style="TButton")
        self.label_lab_control(self.lab_previous,"Voriger Hinweis")
        self.label_lab_control(self.lab_next,"Nächster Hinweis")
        self.navigate_lab_clue(0)

    def navigate_lab_clue(self, index):
        clues = self.puzzle.view["clues"]
        self.lab_clue_index = max(0,min(len(clues)-1,index))
        self.canvas.itemconfigure(self.lab_clue_header,text=f"Hinweis {self.lab_clue_index+1} von {len(clues)}")
        self.canvas.itemconfigure(self.lab_clue_text,text=clues[self.lab_clue_index])
        self.lab_previous.configure(state="normal" if self.lab_clue_index else "disabled")
        self.lab_next.configure(state="normal" if self.lab_clue_index+1 < len(clues) else "disabled")

    def render_einstein(self):
        view = self.puzzle.view
        self.einstein_groups = (view["columns"], *view["groups"].values())
        groups = self.einstein_groups
        titles = ("Position", *view["groups"])
        size = len(groups[0])
        step, left, top = 30, 126, 288
        block = size*step
        side = (len(groups)-1)*block
        self.lab_board_width = left+side+16
        self.einstein_geometry = (left,top,step)
        self.einstein_symbols = {}
        self.einstein_display = {}
        self.einstein_excluding = False
        self.render_lab_clue_bar()
        self.einstein_match_button = self.activity_button(
            "✓ Zuordnen", lambda: self.set_einstein_tool(False), 80, 161, 130,
            height=34, style="DifficultyOn.TButton")
        self.einstein_exclude_button = self.activity_button(
            "× Ausschließen", lambda: self.set_einstein_tool(True), 240, 161, 168,
            height=34, style="TButton")
        controls = set(self.canvas.find_withtag("all"))
        for column, entries in enumerate(groups[:-1]):
            x = left+column*block
            self.lab_card(top-102,102,x,block)
            self.canvas.create_text(x+block/2,top-90,text=titles[column],
                                    fill=BLUE,font=("Helvetica",11,"bold"))
            for i, name in enumerate(entries):
                xx = x+(i+.5)*step
                self.canvas.create_line(xx-step/2,top-78,xx-step/2,top,fill=LINE)
                self.canvas.create_text(xx,top-7,text=name,angle=90,anchor="w",
                                        fill=INK,font=("Helvetica",10))
        for row, entries in enumerate(reversed(groups[1:])):
            y = top+row*block
            row_group = len(groups)-1-row
            self.canvas.create_rectangle(14,y,left,y+block,fill=PAPER,outline=LINE)
            self.canvas.create_rectangle(14,y,39,y+block,fill="#e5eef3",outline=LINE)
            self.canvas.create_text(27,y+block/2,text=titles[row_group],angle=90,
                                    fill=BLUE,font=("Helvetica",10,"bold"))
            for r, name in enumerate(entries):
                yy = y+r*step
                self.canvas.create_line(39,yy,left,yy,fill=LINE)
                self.canvas.create_text(45,yy+step/2,text=name,anchor="w",fill=INK,font=("Helvetica",10))
                for column, peers in enumerate(groups[:row_group]):
                    for col, peer in enumerate(peers):
                        x = left+column*block+col*step
                        pair = (name,peer)
                        self.lab_variable(pair)
                        tags = ("einstein-cell",self.einstein_cell_tag(pair))
                        if column==0:
                            tags += (f"lab-row:{name}",)
                        self.canvas.create_rectangle(x,yy,x+step,yy+step,
                            fill=PAPER if (row+column)%2 else "#edf3ee",outline=LINE,tags=tags)
                        self.einstein_symbols[pair] = self.canvas.create_text(
                            x+step/2,yy+step/2,text="",font=("Helvetica",14,"bold"),
                            tags=(f"einstein-mark:{name}:{peer}",))
            for column in range(row_group):
                x = left+column*block
                self.canvas.create_rectangle(x,y,x+block,y+block,outline=ACCENT,width=1.6)
        self.canvas.bind("<Button-1>", self.click_einstein)
        self.canvas.configure(cursor="hand2")
        self.lab_bottom = top+side+16
        self.einstein_grid_items = set(self.canvas.find_withtag("all")) - controls
        self.render_lab_clues(self.lab_bottom+65)
        self.einstein_clue_items = set(self.canvas.find_withtag("all")) - controls - self.einstein_grid_items
        self.einstein_compact = self.lab_board_width, self.lab_bottom, self.lab_scroll_end
        self.einstein_wide = False

    def layout_einstein(self, viewport_width):
        compact_width, compact_bottom, compact_end = self.einstein_compact
        grid_x, grid_y = 456, -176  # Make room for the clues next to the grid.
        wide_width = compact_width + grid_x
        wide = viewport_width >= .9 * wide_width + 8
        if wide == self.einstein_wide:
            return
        direction = 1 if wide else -1
        self.einstein_wide = wide
        left, top, step = self.einstein_geometry
        self.einstein_geometry = left + direction * grid_x, top + direction * grid_y, step
        zoom = self.canvas.zoom
        for item in self.einstein_grid_items:
            self.canvas.move(item, direction * grid_x * zoom, direction * grid_y * zoom)
        clues_y = 196 - (compact_bottom + 65)
        for item in self.einstein_clue_items:
            self.canvas.move(item, 0, direction * clues_y * zoom)
        self.lab_board_width = wide_width if wide else compact_width
        self.lab_bottom = compact_bottom + grid_y if wide else compact_bottom
        self.lab_scroll_end = max(self.lab_bottom + 60, compact_end + clues_y) if wide else compact_end
        self.canvas.coords("lab-check", 106 + (grid_x if wide else 0), self.lab_bottom + 25)
        self.canvas.configure(scrollregion=(0, 0, self.lab_board_width, self.lab_scroll_end))
        self.clear_hint()
        self.refresh_assist_review()

    @staticmethod
    def einstein_cell_tag(pair):
        return f"einstein-cell:{pair[0]}:{pair[1]}"

    def set_einstein_tool(self, excluding):
        if not self.busy and not self.showing_solution:
            self.einstein_excluding = excluding
            self.paint_einstein()

    def einstein_marks(self):
        return {pair: var.get()=="1" for pair,var in self.vars.items() if var.get()}

    def einstein_relations(self):
        return EinsteinRelations(self.einstein_groups, self.einstein_marks())

    def einstein_solution_positions(self):
        return self.puzzle.solution | {house:i for i,house in enumerate(self.einstein_groups[0])}

    def wrong_einstein_marks(self):
        positions = self.einstein_solution_positions()
        return [pair for pair,match in self.einstein_marks().items()
                if match != (positions[pair[0]]==positions[pair[1]])]

    def click_einstein(self, event):
        if self.busy or self.showing_solution:
            return
        left,top,step = self.einstein_geometry
        x,y = self.canvas.canvasx(event.x)-left, self.canvas.canvasy(event.y)-top
        groups = self.einstein_groups
        size = len(groups[0])
        row, r = divmod(int(y//step),size)
        column, c = divmod(int(x//step),size)
        row_group = len(groups)-1-row
        if not (0 < row_group < len(groups) and 0 <= column < row_group):
            return
        pair = (groups[row_group][r],groups[column][c])
        var = self.vars[pair]
        if var.get():
            var.set("")
        elif self.einstein_relations().match(*pair) is None:
            var.set("0" if self.einstein_excluding else "1")
        else:
            self.status.configure(text="Dieses Feld ist durch vorhandene Markierungen festgelegt.",foreground=MUTED)
        return "break"

    def paint_einstein(self):
        marks = self.einstein_marks()
        relations = EinsteinRelations(self.einstein_groups,marks)
        positions = self.einstein_solution_positions() if self.showing_solution else None
        for pair, item in self.einstein_symbols.items():
            match = (positions[pair[0]]==positions[pair[1]]) if positions is not None else relations.match(*pair)
            symbol = "" if match is None else "✓" if match else "×"
            color = ACCENT if match else "#4d6671" if pair in marks and not self.showing_solution else "#89958b"
            display = symbol,color
            if display!=self.einstein_display.get(pair):
                self.canvas.itemconfigure(item,text=symbol,fill=color)
                self.einstein_display[pair] = display
        for button, excluding in ((self.einstein_match_button,False),(self.einstein_exclude_button,True)):
            style = "DifficultyOn.TButton" if excluding==self.einstein_excluding else "TButton"
            button.configure(state="disabled" if self.showing_solution else "normal",style=style)

    def render_timeline(self):
        view = self.puzzle.view
        self.lab_board_width = 548 if len(view["times"]) == 5 else 472
        self.lab_timeline = {}
        self.render_lab_clue_bar()
        width = (self.lab_board_width-97)//len(view["times"])
        for slot, name in enumerate(view["times"]):
            self.lab_text(92+slot*width,153,name,color=BLUE,bold=True)
        for row, person in enumerate(view["people"]):
            y = 183+row*60
            for key in view["events"][person]:
                if key not in self.puzzle.givens:
                    self.lab_variable(key)
            self.lab_text(15,y+12,person,bold=True)
            for slot, _ in enumerate(view["times"]):
                x = 78+slot*width
                self.lab_card(y,44,x,width-5,tags=(f"lab-slot:{person}:{slot}",))
                control = self.lab_dropdown(x+(width-5)/2,y+22,f"{person}, {view['times'][slot]}",
                                            ("—", *view["places"]),
                                            lambda value,p=person,j=slot:self.set_timeline_value(p,j,value),
                                            width=width-8)
                self.lab_timeline[person,slot] = control
        self.lab_bottom = 193+len(view["people"])*60
        self.render_lab_clues(self.lab_bottom+63)

    def set_timeline_value(self, person, slot, selection):
        if self.busy or self.updating or self.showing_solution:
            return
        keys = self.puzzle.view["events"][person]
        key = keys[selection] if selection >= 0 else None
        if key in self.puzzle.givens or any(self.puzzle.givens.get(k)==slot for k in keys):
            self.paint_lab()
            return
        self.updating = True
        for k in keys:
            if k in self.vars and self.vars[k].get() == str(slot):
                self.vars[k].set("")
        if key:
            self.vars[key].set(str(slot))
        self.updating = False
        self.on_change()

    def render_liar(self):
        self.lab_people_buttons = {}
        view = self.puzzle.view
        self.lab_person = view["people"][0]
        for i, name in enumerate(view["people"]):
            row, col = divmod(i,5)
            if name not in self.puzzle.givens:
                self.lab_variable(name)
            self.lab_people_buttons[name] = self.activity_button(
                name,lambda p=name:self.pick_villager(p),51+87*col,34+43*row,82,height=36,
                tags=(f"lab-person:{name}",), style="TButton",
            )
        self.lab_card(244,205)
        self.lab_person_title = self.lab_text(27,258,"",bold=True,color=BLUE,size=14)
        self.lab_statements = [self.lab_text(27,296+31*i,"",width=396) for i in range(3)]
        self.lab_role_buttons = [self.activity_button(role,lambda role=i:self.select_lab_value(self.lab_person,role),
                                  84+i*142,426,133,height=34,style="TButton") for i,role in enumerate(view["roles"])]
        self.lab_bottom = 456

    def pick_villager(self, name):
        self.lab_person = name
        self.clear_hint()
        self.paint_lab()

    def render_machine(self):
        view = self.puzzle.view
        self.lab_variable("Regel")
        self.lab_card(16,125)
        self.lab_text(27,28,"Eingabe (A, B)   →   Maschine   →   Ausgabe",bold=True,color=BLUE)
        for i,(a,b,result) in enumerate(view["samples"]):
            self.lab_text(44,62+i*31,f"({a}, {b})",size=15)
            self.lab_text(210,62+i*31,"→",size=15,color=MUTED)
            self.lab_text(340,62+i*31,str(result),size=15,bold=True)
        self.lab_text(27,167,"A",bold=True)
        a = self.lab_input(79,177,64,"Eingabe A",value="1")
        self.lab_text(127,167,"B",bold=True)
        b = self.lab_input(179,177,64,"Eingabe B",value="2")
        self.lab_test_button = self.activity_button("Testen",lambda:self.test_machine(a.get(),b.get()),293,177,124,height=36)
        self.lab_test_result = self.lab_text(26,211,"Noch keine eigenen Tests",width=405,color=MUTED)
        self.lab_text(26,292,"Welche Regel passt?",bold=True,color=BLUE)
        for i, opt in enumerate(view["options"]):
            self.lab_option(FUNCTIONS[opt][0],"Regel",i,116+212*(i%2),334+43*(i//2),width=194)
        self.lab_bottom = 361+43*((len(view["options"])-1)//2)

    def test_machine(self, a, b):
        if self.busy or self.showing_solution:
            return
        try:
            a,b = int(a),int(b)
            if max(abs(a),abs(b)) > 99:
                raise ValueError
        except ValueError:
            self.canvas.itemconfigure(self.lab_test_result,text="Gib zwei ganze Zahlen zwischen −99 und 99 ein.")
            return
        view = self.puzzle.view
        rule = view["options"][self.puzzle.solution["Regel"]]
        result = FUNCTIONS[rule][1](a,b)
        self.lab_tests.append((a,b,result))
        self.clear_hint()
        self.paint_lab()

    def shape_symbol(self, symbol, x, y, radius, ink, *, tags=()):
        c = self.canvas
        if symbol == 0:
            c.create_oval(x-radius,y-radius,x+radius,y+radius,fill=ink,outline="",tags=tags)
        else:
            if symbol == 1:
                points = (x,y-radius,x+radius,y+radius,x-radius,y+radius)
            elif symbol == 2:
                points = (x-radius,y-radius,x+radius,y-radius,x+radius,y+radius,x-radius,y+radius)
            else:
                points = (x,y-radius,x+radius,y,x,y+radius,x-radius,y)
            c.create_polygon(*points,fill=ink,outline="",tags=tags)

    def render_balance(self):
        view = self.puzzle.view
        y = 14
        for i, equation in enumerate(view["scales"],1):
            self.draw_scale(f"Wägung {i}", y, equation["left"], equation["right"],
                            equation["grams_left"], equation["grams_right"], tilt=equation["tilt"])
            y += 160
        self.lab_card(y,118)
        self.lab_text(26,y+12,"Gewicht pro Symbol in g",bold=True,color=BLUE)
        for i, symbol in enumerate(view["symbols"]):
            x = 71+i*102
            self.shape_symbol(i,x,y+54,11,COLORS[i])
            self.lab_input(x,y+89,72,f"Gewicht {symbol}",key=symbol)
        y += 130
        if view["experiment"]:
            self.lab_card(y,172)
            self.lab_text(26,y+10,"Eigene Wägung",bold=True,color=BLUE)
            self.lab_text(26,y+57,"Links",bold=True)
            self.lab_text(26,y+98,"Rechts",bold=True)
            left,right = [],[]
            for i,symbol in enumerate((*view["symbols"],"g")):
                x = 113+i*86
                if symbol == "g":
                    self.canvas.create_text(x,y+37,text="Gewicht (g)",fill=BLUE,font=("Helvetica",10,"bold"))
                else:
                    self.shape_symbol(i,x,y+36,8,COLORS[i])
                left.append(self.lab_input(x,y+65,62,f"Links {symbol}",value="0"))
                right.append(self.lab_input(x,y+106,62,f"Rechts {symbol}",value="0"))
            self.lab_scale_button = self.activity_button("Wiegen",lambda:self.test_balance(left,right),
                                                         79,y+146,103,height=32)
            self.lab_scale_y = y+184
            self.lab_card(self.lab_scale_y,148)
            self.lab_text(26,self.lab_scale_y+13,"Ergebnis",bold=True,color=BLUE)
            self.lab_text(26,self.lab_scale_y+46,"Wähle die Gewichte für beide Schalen und klicke auf Wiegen.",
                          width=376,color=MUTED,tags=("lab-scale-instructions",))
            y = self.lab_scale_y+158
        self.lab_bottom = y

    def draw_scale(self, title, y, left, right, grams_left, grams_right, *, tilt, experimental=False):
        c = self.canvas
        tags = ("lab-scale-test",) if experimental else ("lab-scale",)
        beam, pivot, span = y+53, 226, 110
        offset = 11*tilt
        self.lab_card(y,148,tags=tags)
        self.lab_text(26,y+13,title,bold=True,color=BLUE,tags=tags)
        result = "Links schwerer" if tilt>0 else "Rechts schwerer" if tilt<0 else "Im Gleichgewicht"
        c.create_text(426,y+21,text=result,anchor="e",fill=ACCENT,font=("Helvetica",11,"bold"),tags=tags)
        c.create_polygon(pivot,beam,pivot-17,y+126,pivot+17,y+126,
                         fill="#637973",outline="",tags=tags)
        c.create_line(pivot-28,y+127,pivot+28,y+127,fill="#45625a",width=4,capstyle="round",tags=tags)
        c.create_line(pivot-span,beam+offset,pivot+span,beam-offset,
                      fill="#344f48",width=5,capstyle="round",tags=tags)
        c.create_oval(pivot-4,beam-4,pivot+4,beam+4,fill="#f3e8ce",outline="#344f48",tags=tags)
        self.draw_scale_pan(pivot-span,beam+offset,left,grams_left,tilt>0,tags)
        self.draw_scale_pan(pivot+span,beam-offset,right,grams_right,tilt<0,tags)
        return result

    def draw_scale_pan(self, x, suspension, counts, grams, heavy, tags):
        c = self.canvas
        tray = suspension+57
        half = 82
        c.create_line(x-half,suspension+7,x+half,suspension+7,fill="#91a59b",tags=tags)
        for edge in (x-half,x+half):
            c.create_line(edge,suspension+7,edge,tray,fill="#91a59b",width=1.6,tags=tags)
        c.create_line(x,suspension,x,suspension+7,fill="#637973",width=2,tags=tags)
        c.create_polygon(x-half,tray,x+half,tray,x+half-7,tray+10,x-half+7,tray+10,
                         fill="#c9e0d2" if heavy else "#e3eae4",outline="#536f63",width=1.4,tags=tags)
        pieces = [(i,count) for i,count in enumerate(counts) if count]
        widths = [32 if count>1 else 23 for _, count in pieces]
        gap = 5
        span = sum(widths)+(50 if grams else 0)+max(0,len(widths)+bool(grams)-1)*gap
        left = x-max(0,span)/2
        for (symbol,count),width in zip(pieces,widths):
            c.create_rectangle(left,tray-27,left+width,tray-1,fill="#fcfaf3",outline="#bbc8be",tags=tags)
            self.shape_symbol(symbol,left+(10 if count>1 else width/2),tray-14,7,COLORS[symbol],tags=tags)
            if count>1:
                c.create_text(left+23,tray-14,text=f"×{count}",fill=INK,font=("Helvetica",8,"bold"),tags=tags)
            left += width+gap
        if grams:
            c.create_rectangle(left+16,tray-32,left+34,tray-27,fill="#536b78",outline="",tags=tags)
            c.create_polygon(left,tray-1,left+5,tray-27,left+45,tray-27,left+50,tray-1,
                             fill="#536b78",outline="#405564",width=1.2,tags=(*tags,"scale-reference"))
            c.create_text(left+25,tray-14,text=f"{grams} g",fill="white",font=("Helvetica",10,"bold"),
                          tags=(*tags,"scale-reference-label"))

    def test_balance(self,left,right):
        if self.busy or self.showing_solution:
            return
        self.canvas.delete("lab-scale-test")
        self.canvas.itemconfigure("lab-scale-instructions",state="hidden")
        try:
            a,b = [[int(v.get() or "0") for v in side] for side in (left,right)]
            if any(not 0<=v<=5 for v in (*a[:-1],*b[:-1])) or any(not 0<=v<=99 for v in (a[-1],b[-1])):
                raise ValueError
        except ValueError:
            self.lab_text(26,self.lab_scale_y+46,"Erlaubt sind 0–5 Stück je Symbol und 0–99 g.",width=376,
                          color=GOLD,tags=("lab-scale-test",))
            return
        weights = [self.puzzle.solution[k] for k in self.puzzle.view["symbols"]]+[1]
        delta = sum(w*(l-r) for w,l,r in zip(weights,a,b))
        text = self.draw_scale("Ergebnis",self.lab_scale_y,(),(),0,0,experimental=True,tilt=(delta>0)-(delta<0))
        self.status.configure(text=text,foreground=BLUE)
        self.clear_hint()

    def pattern_tile(self, x, y, tile, step, tags=()):
        c = self.canvas
        c.create_rectangle(x,y,x+step,y+step,fill=PAPER if tile else "#edeadf",
                           outline=LINE,width=1.3,tags=tags)
        if tile is None:
            self.lab_text(x+step/2-7,y+step/2-19,"?",size=21,bold=True,color=MUTED,tags=tags)
            return
        for lane,(shape,color,slot) in enumerate(tile):
            if len(tile)==2:
                cx,cy,radius = (.32,.5,.18) if lane==0 else (.72,.5,.15)
            elif lane < 2:
                cx,cy,radius = .29,(.28 if lane==0 else .74),.16
            else:
                r,col = divmod(slot,2)
                cx,cy,radius = .64+.21*col,.36+.27*r,.088
                c.create_rectangle(x+step*.52,y+step*.19,x+step*.96,y+step*.81,
                                   fill="#f1efe6",outline=LINE,tags=tags)
            self.shape_symbol(shape,x+step*cx,y+step*cy,step*radius,COLORS[color],tags=tags)

    def render_pattern(self):
        view = self.puzzle.view
        self.lab_variable("Teil")
        step,size = 63,view["size"]
        for i,tile in enumerate(view["tiles"]):
            row,col = divmod(i,size)
            self.pattern_tile(26+col*step,20+row*step,tile,step-3,tags=(f"lab-pattern:{i}",))
        y = 35+size*step
        self.lab_text(26,y,"Wähle das passende Teil",bold=True,color=BLUE)
        for i,tile in enumerate(view["options"]):
            row,col = divmod(i,3)
            x,y1 = 29+col*140,y+37+row*102
            self.pattern_tile(x+26,y1,tile,59)
            names = ("blau","rot","grün","violett","orange","grau")
            label = f"Teil {i+1}, " + ", ".join(f"{SHAPES[a]} {names[b]}" for a,b,_ in tile)
            if len(tile)==3:
                label += " im Positionsfeld " + ("oben links","oben rechts","unten links","unten rechts")[tile[2][2]]
            self.lab_option(f"Teil {i+1}","Teil",i,x+55,y1+78,width=105,label=label)
        self.lab_bottom = y+48+102*((len(view["options"])+2)//3)

    def draw_cube(self, x, y, triple):
        c = self.canvas
        top,left,right = triple
        a,b,d,e,f,g,h = (x,y),(x+43,y+22),(x,y+44),(x-43,y+22),(x-43,y+65),(x,y+87),(x+43,y+65)
        for mark,points,dx,dy in ((top,(a,b,d,e),0,20),(left,(e,d,g,f),-22,54),(right,(d,b,h,g),22,54)):
            ink = COLORS[CUBE_SYMBOLS.index(mark)]
            c.create_polygon(*(v for p in points for v in p),fill=ink,outline="#293932",width=1.3)
            c.create_text(x+dx,y+dy,text=mark,fill="white",font=("Helvetica",15,"bold"))

    def render_cube_net(self):
        view = self.puzzle.view
        self.lab_variable("Würfel")
        for row,col,mark in view["net"]:
            x,y = 27+col*40,18+row*40
            self.canvas.create_rectangle(x,y,x+39,y+39,fill=COLORS[CUBE_SYMBOLS.index(mark)],outline="#312f2a")
            self.canvas.create_text(x+19,y+20,text=mark,fill="white",font=("Helvetica",15,"bold"))
        row = max(r for r,_,_ in view["net"])+1
        y = 36+row*40
        self.lab_text(26,y,"Wähle den gefalteten Würfel",bold=True,color=BLUE)
        for i,triple in enumerate(view["options"]):
            r,c = divmod(i,3)
            x,y1 = 77+c*146,y+32+r*131
            self.draw_cube(x,y1,triple)
            self.lab_option(f"Würfel {i+1}","Würfel",i,x,y1+106,
                            label=f"Würfel {i+1}. Oben {triple[0]}, links {triple[1]}, rechts {triple[2]}")
        self.lab_bottom = y+35+131*((len(view["options"])+2)//3)

    def lab_values(self):
        if self.puzzle.type_id == "einsteinraetsel":
            return self.einstein_relations().house_assignments(self.einstein_groups[0])
        values = {}
        for key,var in self.vars.items():
            text = var.get().strip()
            if text:
                try:
                    values[key] = int(text)
                except ValueError:
                    values[key] = text
        return values

    def select_lab_value(self,key,value):
        if not self.busy and not self.showing_solution and key in self.vars:
            self.vars[key].set(str(value) if value >= 0 else "")

    def paint_lab(self):
        mode = self.puzzle.view["mode"]
        v = self.puzzle.view
        answers = self.puzzle.givens | self.lab_values()
        state = "disabled" if self.showing_solution else "normal"
        for control in self.lab_inputs:
            control.configure(state=state)
        for button,key,value in self.lab_choices:
            button.configure(style="DifficultyOn.TButton" if answers.get(key)==value else "TButton",state=state)
        self.lab_check.configure(state=state)
        if mode == "einsteinraetsel":
            self.paint_einstein()
        elif mode == "zeitliniendetektiv":
            for (person,slot), control in self.lab_timeline.items():
                keys = v["events"][person]
                value = next((i+1 for i,k in enumerate(keys) if answers.get(k)==slot),0)
                if control.current()!=value:
                    control.current(value)
                fixed = any(self.puzzle.givens.get(k)==slot for k in keys)
                control.configure(state="disabled" if fixed or self.showing_solution else "readonly")
                self.canvas.itemconfigure(f"lab-slot:{person}:{slot}",fill=TIMELINE_TINTS[value-1] if value else PAPER,
                                          outline=BLUE if fixed else LINE,width=2 if fixed else 1.3)
        elif mode == "luegnerdorf":
            name = self.lab_person
            for person, button in self.lab_people_buttons.items():
                value = answers.get(person)
                text = person if value is None else f"{person} · {ROLE_TAGS[value]}"
                button.configure(text=text,style="DifficultyOn.TButton" if person==name else "TButton")
            suffix = " · vorgegebene Rolle" if name in self.puzzle.givens else ""
            self.canvas.itemconfigure(self.lab_person_title,text=name+suffix)
            for i,item in enumerate(self.lab_statements):
                clues = v["statements"][name]
                self.canvas.itemconfigure(item,text=f"{i+1}. {clues[i]}" if i<len(clues) else "")
            for i, button in enumerate(self.lab_role_buttons):
                button.configure(style="DifficultyOn.TButton" if answers.get(name)==i else "TButton",
                                 state="disabled" if name in self.puzzle.givens else state)
        elif mode == "unbekannte-maschine":
            self.lab_test_button.configure(state=state)
            text = "Noch keine eigenen Tests" if not self.lab_tests else (f"Eigene Tests · {len(self.lab_tests)}\n" +
                   "    ·    ".join(f"({a}, {b}) → {r}" for a,b,r in self.lab_tests[-3:]))
            self.canvas.itemconfigure(self.lab_test_result,text=text)
        elif mode == "balkenwaage" and v["experiment"]:
            self.lab_scale_button.configure(state=state)
        if hasattr(self,"lab_scroll_end") and mode in ("einsteinraetsel","zeitliniendetektiv"):
            self.canvas.configure(scrollregion=(0,0,self.lab_board_width,self.lab_scroll_end))

    def on_lab_change(self):
        self.hide_success(reset=True)
        self.dismiss_error(reset=True)
        self.paint_lab()
        values = self.lab_values()
        text = (f"{len(values)} von {len(self.puzzle.editable)} Eigenschaften einem Haus zugeordnet."
                if self.puzzle.type_id == "einsteinraetsel" else f"{len(values)} von {len(self.vars)} Feldern ausgefüllt.")
        self.status.configure(text=text,foreground=MUTED)

    def check_lab(self):
        if self.showing_solution or self.busy:
            return
        if self.puzzle.type_id == "einsteinraetsel":
            wrong_marks = self.wrong_einstein_marks()
            if wrong_marks:
                self.show_error_count(len(wrong_marks))
                return
        status, wrong = self.puzzle.check(self.lab_values())
        if status == "correct":
            view = self.puzzle.view
            if view["mode"] == "unbekannte-maschine":
                remaining = len(machine_candidates(view,self.lab_tests))
                if remaining > 1:
                    self.status.configure(text=f"Zu den Messwerten passen noch {remaining} Regeln. Teste weitere Eingaben.",
                                          foreground=MUTED)
                    return
            self.show_success()
        elif status == "incomplete":
            self.status.configure(text="Fülle zuerst die offenen Felder aus.",foreground=MUTED)
        else:
            self.show_error_count(len(wrong) or 1)

    def toggle_logic_lab_solution(self):
        self.showing_solution = not self.showing_solution
        self.updating = True
        if self.puzzle.type_id != "einsteinraetsel":
            if self.showing_solution:
                self.lab_saved = {key:var.get() for key,var in self.vars.items()}
            for key,var in self.vars.items():
                var.set(str(self.puzzle.solution[key]) if self.showing_solution else self.lab_saved[key])
        self.updating = False
        self.solution_button.configure(text="Zurück zu meinen Eingaben" if self.showing_solution else "Lösung ansehen")
        self.reset_button.configure(state="disabled" if self.showing_solution else "normal")
        if self.showing_solution:
            self.paint_lab()
            text = "Beispiel eines gemeinsamen Teilers." if not self.puzzle.analysis["unique"] else "Lösungsansicht"
            self.status.configure(text=text,foreground=ACCENT)
        else:
            self.on_lab_change()

    def reset_logic_lab(self):
        self.reset_logic_lab_tools()
        self.reset_entries()

    def reset_logic_lab_tools(self):
        self.lab_tests.clear()
        for var,value in self.lab_extra_vars:
            var.set(value)
        if self.puzzle.view["mode"] == "balkenwaage" and self.puzzle.view["experiment"]:
            self.canvas.delete("lab-scale-test")
            self.canvas.itemconfigure("lab-scale-instructions",state="normal")

    def position_logic_lab(self,key,value=None,*,hint=True):
        view = self.puzzle.view
        mode = view["mode"]
        if mode == "einsteinraetsel":
            if value is None:
                self.mark_hint_target("lab-row",key,hint=hint)
            else:
                pair = (key,self.einstein_groups[0][value])
                self.outline_assist(self.canvas.bbox(self.einstein_cell_tag(pair)),hint=hint)
        elif mode == "luegnerdorf":
            self.mark_hint_target("lab-person",key,hint=hint)
        elif mode == "zeitliniendetektiv":
            person = key.split(" / ",1)[0]
            if value is not None:
                self.mark_hint_target("lab-slot",f"{person}:{value}",hint=hint)
            else:
                for slot in range(len(view["times"])):
                    self.mark_hint_target("lab-slot",f"{person}:{slot}",hint=hint)
        else:
            self.outline_assist(self.canvas.bbox(f"assist-field:{key}"),hint=hint)

    def logic_lab_hint(self):
        p,v = self.puzzle,self.puzzle.view
        mode = v["mode"]
        if mode == "einsteinraetsel":
            wrong = self.wrong_einstein_marks()
            if wrong:
                self.outline_assist(self.canvas.bbox(self.einstein_cell_tag(wrong[0])),hint=True)
                return "Prüfe die markierte Kombination. Sie widerspricht den Hinweisen."
        if mode in ("einsteinraetsel","zeitliniendetektiv","luegnerdorf"):
            return self.deduction_lab_hint()
        if mode == "unbekannte-maschine":
            candidates = machine_candidates(v,self.lab_tests)
            if len(candidates)==1:
                return "Vergleiche deine Messwerte mit allen vorgeschlagenen Regeln. Nur eine Regel liefert jedes Ergebnis."
            a,b = max(((a,b) for a in range(5) for b in range(5)),
                      key=lambda pair:len({FUNCTIONS[i][1](*pair) for i in candidates}))
            return f"Teste A = {a} und B = {b}. Diese Eingabe liefert für die noch möglichen Regeln unterschiedliche Ergebnisse."
        if mode == "mustervervollstaendigung":
            gap = v["gap"]
            self.mark_hint_target("lab-pattern",gap)
            row,col = divmod(gap,v["size"])
            shape = ("Verfolge zunächst die Form des linken Symbols in einer vollständigen Zeile." if p.difficulty=="mittel"
                     else "Verfolge zuerst, wie das kleine Symbol im rechten Bereich seine Position von Feld zu Feld ändert.")
            return f"Die Lücke liegt in Zeile {row+1}, Spalte {col+1}. {shape} Übertrage die Regel auf die Lücke."
        if mode == "wuerfelnetz":
            return self.cube_hint()
        if mode == "balkenwaage":
            first = v["scales"][0]
            second = next(i for i,row in enumerate(v["scales"],1)
                          if row["left"]==first["left"] and row["right"]==first["right"] and row["tilt"]!=first["tilt"])
            return (f"Vergleiche Waage 1 und {second}. Auf beiden liegen dieselben Symbole. "
                    "Die unterschiedlichen Referenzgewichte grenzen den Gewichtsunterschied der Symbolgruppen auf eine ganze Zahl ein.")
        return v.get("hint")

    def deduction_lab_hint(self):
        p,v = self.puzzle,self.puzzle.view
        known = p.givens|self.lab_values()
        domains = {k:{known[k]} if k in known else d for k,d in p.model.domains.items()}
        candidates = []
        for i,rule in enumerate(p.model.constraints):
            reduced = {key:domains[key].copy() for key in rule.keys}
            try:
                rule.reduce(reduced)
            except Contradiction:
                return "Die bisherigen Angaben widersprechen sich. Prüfe die markierten Zuordnungen."
            for key, remaining in reduced.items():
                if key not in known and remaining != domains[key]:
                    candidates.append((len(remaining),-len(domains[key]-remaining),i,key,remaining))
        if not candidates:
            return "Alle Zuordnungen stimmen." if len(known)==len(domains) else None
        _,_,i,key,remaining = min(candidates,key=lambda item:item[:4])
        self.position_logic_lab(key)
        if v["mode"]=="luegnerdorf":
            speaker = v["people"][i]
            self.lab_person = speaker
            self.paint_lab()
            return (f"Gehe die Aussagen von {speaker} der Reihe nach durch. "
                    f"Welche Rollen für {key} vertragen sich mit der Reihenfolge von Wahrheit und Lüge?")
        first = v["first_clue_rule"]
        clue = v["clues"][i-first] if i>=first else "Jede Position wird innerhalb derselben Gruppe einmal vergeben."
        if i>=first:
            self.navigate_lab_clue(i-first)
        return f"{clue} Welche Möglichkeiten scheiden damit für „{key}“ aus?"

    def cube_hint(self):
        v = self.puzzle.view
        normals = fold_net({(r,c) for r,c,_ in v["net"]})
        faces = {mark:normals[r,c] for r,c,mark in v["net"]}
        selected = self.lab_values().get("Würfel")
        indices = range(len(v["options"])) if selected is None else [selected]
        for index in indices:
            top,left,right = v["options"][index]
            if cross(faces[left],faces[right]) == faces[top]:
                if selected is not None:
                    return "Deine Auswahl stimmt. Prüfe, wie die drei Flächen beim Falten an derselben Ecke zusammentreffen."
                continue
            self.mark_hint_target("lab-option",f"Würfel:{index}")
            for a,b in ((top,left),(top,right),(left,right)):
                if faces[a] == negative(faces[b]):
                    return f"Prüfe Würfel {index+1}. Im Netz liegen {a} und {b} nach dem Falten gegenüber. Beide können an dieser Ecke nicht sichtbar sein."
            return (f"Prüfe Würfel {index+1}. Halte beim Falten {top} nach oben und {left} nach links. "
                    f"Verfolge, ob {right} dann wirklich rechts zu sehen ist.")
