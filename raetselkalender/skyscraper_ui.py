"""Board and hints for Hochhäuser. The numbers are typed like in every other grid."""
from .skyscrapers import SIDES, next_step, street, visible
from .solver import Contradiction

PAPER, INK, LINE = "#fffef9", "#233a32", "#d1d8cf"
DONE, WRONG = "#72837a", "#9a3c30"
MARGIN, STEP = 44, 51

FROM = {"left": ("von links", "from the left"), "right": ("von rechts", "from the right"),
        "top": ("von oben", "from above"), "bottom": ("von unten", "from below")}
SIDE = {"left": ("links von Zeile", "to the left of row"), "right": ("rechts von Zeile", "to the right of row"),
        "top": ("über Spalte", "above column"), "bottom": ("unter Spalte", "below column")}


def line_name(side, index):
    names = ("Zeile", "row") if side in ("left", "right") else ("Spalte", "column")
    return tuple(f"{name} {index+1}" for name in names)


def listing(values, word):
    values = list(map(str, values))
    return values[0] if len(values) == 1 else f"{', '.join(values[:-1])} {word} {values[-1]}"


class SkyscraperUI:
    def render_skyline(self):
        size = self.puzzle.view["size"]
        for r in range(size):
            for c in range(size):
                key = f"{r},{c}"
                x, y = MARGIN+c*STEP, MARGIN+r*STEP
                self.cell_bgs[key] = PAPER
                self.canvas.create_rectangle(x, y, x+STEP, y+STEP, fill=PAPER, outline=LINE,
                                             tags=("grid-cell", f"cell:{key}"))
                self.add_entry(key, x+STEP/2, y+STEP/2, STEP-9)
        end = MARGIN+size*STEP
        self.canvas.create_rectangle(MARGIN, MARGIN, end, end, fill="", outline=INK, width=2, tags=("skyline-frame",))
        self.canvas.configure(scrollregion=(0, 0, end+MARGIN, end+MARGIN))
        self.paint_skyline()

    def skyline_place(self, side, index):
        """Centre of a border number and the direction in which it looks."""
        end = MARGIN+self.puzzle.view["size"]*STEP
        middle = MARGIN+(index+.5)*STEP
        return {"left": (MARGIN-25, middle, 1, 0), "right": (end+25, middle, -1, 0),
                "top": (middle, MARGIN-25, 0, 1), "bottom": (middle, end+25, 0, -1)}[side]

    def skyline_values(self):
        values = {}
        for key, var in self.vars.items():
            text = var.get().strip()
            if text.isdecimal() and int(text) in self.puzzle.model.domains[key]:
                values[key] = int(text)
        return values

    def paint_skyline(self):
        self.canvas.delete("skyline-mark")
        size, values = self.puzzle.view["size"], self.skyline_values()
        for side in SIDES:
            for i, count in enumerate(self.puzzle.view["skyline"][side]):
                if not count:
                    continue
                heights = [values.get(key) for key in street(size, side, i)]
                full = None not in heights and len(set(heights)) == size
                state = "open" if not full else "done" if visible(heights) == count else "wrong"
                color = {"open": INK, "done": DONE, "wrong": WRONG}[state]
                x, y, dx, dy = self.skyline_place(side, i)
                self.canvas.create_text(x, y, text=str(count), fill=color,
                                        font=("Helvetica", 16) if state == "done" else ("Helvetica", 16, "bold"),
                                        tags=("skyline-mark", f"skyline-clue:{side}:{i}", f"skyline-{state}"))
                x, y = x+14*dx, y+14*dy
                self.canvas.create_line(x-2*dx+4*dy, y-2*dy+4*dx, x+2*dx, y+2*dy, x-2*dx-4*dy, y-2*dy-4*dx,
                                        fill=color, width=2, tags=("skyline-mark",))

    def on_skyline_change(self):
        self.paint_skyline()
        self.check_entries()

    def skyline_reason(self, reason, height):
        side, index = reason.line
        name, others = line_name(side, index), reason.heights
        if reason.kind == "used":
            return (f"{listing(others, 'und')} {'steht' if len(others) == 1 else 'stehen'} schon in {name[0]}",
                    f"{name[1]} already has {listing(others, 'and')}")
        if reason.kind == "place":
            return (f"in {name[0]} ist die {height} auf keinem anderen Feld mehr möglich",
                    f"no other cell in {name[1]} can still take the {height}")
        view_de, view_en = FROM[side]
        count = reason.count
        if count == 1 and height == self.puzzle.view["size"]:
            return (f"{view_de} ist nur 1 Haus zu sehen, also steht vorn das höchste",
                    f"only 1 house is visible {view_en}, so the tallest one stands in front")
        if reason.kind == "limit" and count == self.puzzle.view["size"]:
            return (f"{view_de} sind alle {count} Häuser zu sehen, also werden sie der Reihe nach höher",
                    f"all {count} houses are visible {view_en}, so each one is taller than the one before")
        if reason.kind == "limit":
            return (f"mit {listing(others, 'oder')} wären {view_de} keine {count} Häuser mehr zu sehen, weil dahinter zu wenige höhere stehen können",
                    f"with {listing(others, 'or')} here, {count} houses could no longer be seen {view_en} because too few taller ones fit behind")
        houses = ("genau 1 Haus", "exactly 1 house") if count == 1 else (f"genau {count} Häuser", f"exactly {count} houses")
        return (f"mit {listing(others, 'oder')} wären {view_de} nie {houses[0]} zu sehen",
                f"with {listing(others, 'or')} here, you could never see {houses[1]} {view_en}")

    def skyline_hint(self):
        text = self.discovery_text
        known = self.skyline_values()
        if len(known) == len(self.puzzle.solution):
            return text("Alle Felder sind ausgefüllt und stimmen.", "Every cell is filled in and correct.")
        try:
            step = next_step(self.puzzle, known)
        except Contradiction:
            step = None
        if step is None:
            return ""
        clues = [reason for reason in step.reasons if reason.kind in ("limit", "sight")]
        if not self.hint_stage:
            for reason in clues:
                self.mark_hint_target(f"skyline-clue:{reason.line[0]}", reason.line[1])
            if clues:
                side, index = clues[0].line
                return text(f"Betrachte die {clues[0].count} {SIDE[side][0]} {index+1}. "
                            "Welche Höhen passen dort auf welche Felder?",
                            f"Look at the {clues[0].count} {SIDE[side][1]} {index+1}. Which heights fit in which cells?")
            de, en = line_name(*step.reasons[0].line)
            return text(f"Betrachte {de}. Welche Höhen fehlen noch und wohin passen sie?",
                        f"Look at {en}. Which heights are missing and where do they fit?")
        self.mark_hint_target("cell", step.key)
        r, c = map(int, step.key.split(","))
        reasons = [self.skyline_reason(reason, step.height) for reason in step.reasons]
        de, en = ("; ".join(reason[i] for reason in reasons) for i in (0, 1))
        extra = (" Beachte dabei auch die Höhen, die in den anderen Feldern der Reihe schon ausscheiden.",
                 " Also consider the heights that are already ruled out in the other cells of the line.") if step.indirect else ("", "")
        return text(f"In Zeile {r+1}, Spalte {c+1} steht die {step.height}. Grund: {de}.{extra[0]}",
                    f"Row {r+1}, column {c+1} is {step.height}. Reason: {en}.{extra[1]}")
