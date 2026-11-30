"""Shared two-tap annotations for the atelier's chess boards."""
from math import hypot
import tkinter as tk

ANNOTATED_CHESS_TYPES = frozenset(("schach", "schachraetsel", "schachaufstellung", "schach-labyrinth"))
ARROW_COLORS = {"Gelb": "#eda800", "Grün": "#8ec342", "Rot": "#ee655c", "Blau": "#2f9be4"}
INK, ACCENT = "#233a32", "#27644c"


def chess_arrow_polygon(start, end, step):
    """One silhouette keeps the shaft, elbow and head at the same opacity."""
    x, y = start
    u, v = end
    dx, dy = u-x, v-y
    length = hypot(dx, dy)
    if not length:
        return ()
    if sorted((round(abs(dx)/step), round(abs(dy)/step))) == [1, 2]:
        bend = (u, y) if abs(dx) > abs(dy) else (x, v)
        bx, by = bend
        first = ((bx-x)/hypot(bx-x, by-y), (by-y)/hypot(bx-x, by-y))
        last = ((u-bx)/hypot(u-bx, v-by), (v-by)/hypot(u-bx, v-by))
    else:
        bend = None
        first = last = (dx/length, dy/length)
    half_shaft, half_head = .105*step, .245*step
    tail = (x+.21*step*first[0], y+.21*step*first[1])
    head = (u-.31*step*last[0], v-.31*step*last[1])
    normal_first, normal_last = (-first[1], first[0]), (-last[1], last[0])

    def offset(point, normal, distance):
        return point[0]+normal[0]*distance, point[1]+normal[1]*distance

    def side(sign):
        flank = [offset(tail, normal_first, sign*half_shaft)]
        if bend:
            normal = (normal_first[0]+normal_last[0], normal_first[1]+normal_last[1])
            flank.append(offset(bend, normal, sign*half_shaft))
        flank += [offset(head, normal_last, sign*half_shaft), offset(head, normal_last, sign*half_head)]
        return flank

    return tuple(value for point in (*side(1), end, *reversed(side(-1))) for value in point)


class ChessAnnotationsUI:
    def setup_chess_annotations(self, left, step, center, *, resume="Figuren ziehen"):
        self.chess_annotations = {}
        self.chess_tap_start = None
        self.chess_arrow_mode = False
        self.chess_arrow_color = "Gelb"
        self.chess_arrow_center = center
        self.chess_arrow_step = step
        self.chess_arrow_resume = resume
        self.chess_arrow_button = self.activity_button(
            "Pfeile zeichnen", self.toggle_chess_arrow_mode, left+77, 22, 154, height=34, style="TButton")
        self.chess_clear_button = self.activity_button(
            "Markierungen löschen", self.clear_chess_annotations, left+257, 22, 192, height=34, style="TButton")
        self.canvas.create_text(left, 62, text="Farbe", anchor="w", fill=INK, font=("Helvetica",11,"bold"))
        self.chess_color_buttons = {}
        self.chess_arrow_swatches = []
        for index, (name, color) in enumerate(ARROW_COLORS.items()):
            button = self.activity_button(name, lambda name=name:self.select_chess_arrow_color(name),
                                          left+83+69*index, 62, 66, height=31, style="TButton")
            swatch = tk.PhotoImage(master=self.root,width=9,height=9)
            swatch.put(color,to=(0,0,9,9))
            self.chess_arrow_swatches.append(swatch)
            button.configure(image=swatch,compound="left")
            self.chess_color_buttons[name] = button
        self.chess_arrow_prompt = self.canvas.create_text(
            left, 90, anchor="w", fill=ACCENT, font=("Helvetica",11,"bold"), tags=("chess-arrow-prompt",))
        self.paint_chess_annotation_controls()

    def set_chess_control_pressed(self, button, pressed):
        """The web adapter exposes the same selected state to assistive technology."""

    def paint_chess_annotation_controls(self):
        self.chess_arrow_button.configure(text=self.chess_arrow_resume if self.chess_arrow_mode else "Pfeile zeichnen",
                                         style="DifficultyOn.TButton" if self.chess_arrow_mode else "TButton")
        self.set_chess_control_pressed(self.chess_arrow_button, self.chess_arrow_mode)
        for color, button in self.chess_color_buttons.items():
            selected = color == self.chess_arrow_color
            button.configure(style="DifficultyOn.TButton" if selected else "TButton")
            self.set_chess_control_pressed(button, selected)

    def select_chess_arrow_color(self, color):
        self.chess_arrow_color = color
        self.chess_arrow_mode = True
        self.paint_chess_annotation_controls()
        self.paint_chess_annotations()

    def toggle_chess_arrow_mode(self):
        self.chess_arrow_mode = not self.chess_arrow_mode
        self.chess_tap_start = None
        self.paint_chess_annotation_controls()
        self.paint_chess_annotations()

    def clear_chess_annotations(self):
        self.chess_annotations.clear()
        self.chess_tap_start = None
        self.paint_chess_annotations()

    def handle_chess_annotation(self, square, state):
        if not self.chess_arrow_mode:
            if self.chess_annotations:
                self.clear_chess_annotations()
            return False
        if self.chess_tap_start is None:
            self.chess_tap_start = square
        else:
            key = (self.chess_tap_start,square)
            name = ("Grün" if state & 1 else "Blau" if state & (8 | 0x20000)
                    else "Rot" if state & 4 else self.chess_arrow_color)
            if self.chess_annotations.get(key)==name:
                del self.chess_annotations[key]
            else:
                self.chess_annotations[key] = name
            self.chess_tap_start = None
        self.paint_chess_annotations()
        return True

    def paint_chess_annotations(self):
        c = self.canvas
        c.delete("chess-annotations")
        step = self.chess_arrow_step
        center = self.chess_arrow_center
        for (start,end),name in self.chess_annotations.items():
            x,y = center(start)
            color = ARROW_COLORS[name]
            if start==end:
                r = step*.45
                c.create_rectangle(x-r,y-r,x+r,y+r,outline=color,width=step*.065,
                                   tags=("chess-annotations","chess-note-square"))
            else:
                points = chess_arrow_polygon((x,y), center(end), step)
                c.create_polygon(*points,fill=color,outline="",stipple="gray75",
                                 tags=("chess-annotations","chess-note-arrow"))
        prompt = ""
        if self.chess_arrow_mode:
            prompt = "Startfeld wählen." if self.chess_tap_start is None else "Zielfeld wählen."
        if self.chess_tap_start is not None:
            x,y = center(self.chess_tap_start)
            r = step*.37
            c.create_oval(x-r,y-r,x+r,y+r,outline=ARROW_COLORS[self.chess_arrow_color],
                          width=3,tags=("chess-annotations","chess-note-start"))
        c.itemconfigure(self.chess_arrow_prompt,text=prompt)
        self.chess_clear_button.configure(state="normal" if self.chess_annotations or self.chess_tap_start is not None else "disabled")
